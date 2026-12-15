from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from threading import Barrier

import pytest

from app.core import security_policy as policy
from app.core.exceptions import CommentConflict
from app.db.models.audit_event import AuditEvent
from app.db.models.comment import Comment
from app.db.models.notification import Notification
from app.db.models.ticket import Ticket
from app.db.models.ticket_event import TicketEvent
from app.db.models.user import User
from app.db.session import SessionLocal
from app.schemas.comment import CommentResponse
from app.services.tickets import comments
from app.services.tickets.timeline import get_ticket_timeline
from .conftest import login
from .test_ticket_cancellation import make_ticket


@pytest.fixture
def discussion(db, user_factory):
    owner = user_factory(email="comment.owner@gmail.com")
    tech = user_factory(email="comment.tech@gmail.com", role="technician")
    admin = user_factory(email="comment.admin@gmail.com", role="admin")
    ticket = make_ticket(db, owner, technician_id=tech.id)
    comment = Comment(ticket_id=ticket.id, user_id=owner.id, content="Original reservado")
    db.add(comment)
    db.flush()
    db.add(TicketEvent(ticket_id=ticket.id, user_id=owner.id, event_type="COMMENTED"))
    db.commit()
    return owner, tech, admin, ticket, comment


def mutate(client, ticket_id, comment_id, method, version=1, **kwargs):
    path = f"/api/v1/tickets/{ticket_id}/comments/{comment_id}"
    if method == "patch":
        return client.patch(path, json={"content": "Texto atualizado", "version": version}, **kwargs)
    return client.delete(path, params={"version": version}, **kwargs)


def comment_item(client, ticket_id, suffix="timeline"):
    response = client.get(f"/api/v1/tickets/{ticket_id}/{suffix}")
    assert response.status_code == 200, response.text
    return next(item for item in response.json() if item["type"] == "comment")


def test_create_edit_delete_contract_redaction_and_audit(client, db, discussion):
    owner, _, _, ticket, existing = discussion
    login(client, owner.email)
    created = client.post(f"/api/v1/tickets/{ticket.id}/comments/", json={"content": "  Novo texto  "})
    assert created.status_code == 201, created.text
    data = created.json()
    assert data["content"] == "Novo texto"
    assert data["version"] == 1 and data["edited_at"] is None and data["is_deleted"] is False
    assert data["can_edit"] is True and data["can_delete"] is True
    original_date = data["created_at"]
    event_ids = [e.id for e in db.query(TicketEvent).filter_by(ticket_id=ticket.id)]
    notifications = db.query(Notification).count()
    path = f"/api/v1/tickets/{ticket.id}/comments/{data['id']}"
    edited = client.patch(path, json={"content": "  Linha um\n\tLinha dois  ", "version": 1})
    assert edited.status_code == 200, edited.text
    assert edited.json()["content"] == "Linha um\n\tLinha dois"
    assert edited.json()["created_at"] == original_date
    assert edited.json()["version"] == 2 and edited.json()["edited_at"]
    assert edited.json()["can_edit"] is True and edited.json()["can_delete"] is True
    assert client.patch(path, json={"content": "Tentativa antiga", "version": 1}).status_code == 409
    assert client.delete(path, params={"version": 1}).status_code == 409
    removed = client.delete(path, params={"version": 2})
    assert removed.status_code == 204 and removed.content == b""
    for version in (2, 3):
        assert client.patch(path, json={"content": "Nao restaurar", "version": version}).status_code == 409
        assert client.delete(path, params={"version": version}).status_code == 409

    db.expire_all()
    stored = db.get(Comment, data["id"])
    assert stored.content == "Coment\u00e1rio removido"
    assert "Linha um" not in stored.content
    assert stored.version == 3 and stored.deleted_at and stored.deleted_by_id == owner.id
    assert stored.edited_at and stored.created_at.isoformat() == original_date
    assert CommentResponse.model_validate(stored).model_dump()["content"] is None
    assert [e.id for e in db.query(TicketEvent).filter_by(ticket_id=ticket.id)] == event_ids
    assert db.query(Notification).count() == notifications
    timeline = client.get(f"/api/v1/tickets/{ticket.id}/timeline")
    assert "Linha um" not in timeline.text
    tombstone = next(item for item in timeline.json() if item["type"] == "comment" and item["id"] == stored.id)
    assert tombstone["content"] is None and tombstone["is_deleted"] is True
    assert tombstone["version"] == 3 and tombstone["edited_at"] and tombstone["deleted_at"]
    assert tombstone["can_edit"] is False and tombstone["can_delete"] is False
    mutations = db.query(AuditEvent).filter(AuditEvent.action.in_([
        "ticket.comment_edited", "ticket.comment_deleted",
    ])).order_by(AuditEvent.id).all()
    assert [e.action for e in mutations] == ["ticket.comment_edited", "ticket.comment_deleted"]
    for entry, version in zip(mutations, (2, 3)):
        assert entry.actor_id == owner.id and entry.target_type == "comment" and entry.target_id == stored.id
        assert entry.details == {"ticket_id": ticket.id, "comment_id": stored.id, "version": version}
        assert "Linha" not in json.dumps(entry.details)
    assert db.get(Comment, existing.id).version == 1


@pytest.mark.parametrize("role,own,assigned,can_edit,can_delete", [
    ("user", True, False, True, True),
    ("user", False, False, False, False),
    ("technician", True, True, True, True),
    ("technician", False, True, False, False),
    ("technician", True, False, False, False),
    ("technician", False, False, False, False),
    ("admin", True, False, True, True),
    ("admin", False, False, False, True),
])
def test_permission_matrix(client, db, user_factory, role, own, assigned, can_edit, can_delete):
    owner = user_factory(email="matrix.owner@gmail.com")
    actor = owner if role == "user" else user_factory(email="matrix.actor@gmail.com", role=role)
    ticket = make_ticket(db, owner, technician_id=actor.id if assigned else None)
    comment = Comment(ticket_id=ticket.id, user_id=actor.id if own else (
        user_factory(email="matrix.author@gmail.com").id
    ), content="Mensagem inicial")
    db.add(comment)
    db.commit()
    login(client, actor.email)
    items = get_ticket_timeline(db, ticket.id, current_user=actor)
    item = next(item for item in items if item["type"] == "comment")
    assert (item["can_edit"], item["can_delete"]) == (can_edit, can_delete)
    if role != "technician" or assigned or ticket.technician_id is None:
        assert comment_item(client, ticket.id)["can_edit"] == can_edit
    edited = mutate(client, ticket.id, comment.id, "patch")
    assert edited.status_code == (200 if can_edit else 403), edited.text
    deleted = mutate(client, ticket.id, comment.id, "delete", version=2 if can_edit else 1)
    assert deleted.status_code == (204 if can_delete else 403), deleted.text
    db.expire_all()
    assert db.get(Comment, comment.id).version == 1 + int(can_edit) + int(can_delete)
    if can_delete:
        assert db.get(Comment, comment.id).deleted_by_id == actor.id


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_wrong_ticket_scope_and_comment_ids(client, db, user_factory, discussion, method):
    owner, tech, _, ticket, comment = discussion
    outsider = user_factory(email="comment.outsider@gmail.com")
    other_ticket = make_ticket(db, outsider)
    login(client, outsider.email)
    assert mutate(client, ticket.id, comment.id, method).status_code == 403
    assert mutate(client, ticket.id, comment.id + 500, method).status_code == 403
    assert mutate(client, other_ticket.id, comment.id, method).status_code == 404
    login(client, owner.email)
    assert mutate(client, ticket.id, comment.id + 500, method).status_code == 404
    assert mutate(client, ticket.id + 500, comment.id, method).status_code == 404
    # An ex-technician is still the author but has lost the ticket scope.
    comment.user_id = tech.id
    ticket.technician_id = None
    db.commit()
    login(client, tech.email)
    assert mutate(client, ticket.id, comment.id, method).status_code == 403
    assert comment_item(client, ticket.id)["can_delete"] is False


@pytest.mark.parametrize("state", ["closed", "cancelled", "archived", "deleted"])
@pytest.mark.parametrize("actor_name", ["owner", "admin"])
def test_read_only_ticket_and_archive_capabilities(client, db, discussion, state, actor_name):
    owner, _, admin, ticket, comment = discussion
    if state == "deleted":
        ticket.deleted_at = datetime.now(timezone.utc)
    else:
        ticket.status = state
    db.commit()
    login(client, owner.email if actor_name == "owner" else admin.email)
    for method in ("patch", "delete"):
        response = mutate(client, ticket.id, comment.id, method)
        assert response.status_code == (404 if state == "deleted" else (
            403 if actor_name == "admin" and method == "patch" else 400
        )), response.text
    suffix = "deleted/timeline" if state == "deleted" else "timeline"
    item = comment_item(client, ticket.id, suffix)
    assert item["can_edit"] is False and item["can_delete"] is False
    assert client.post(f"/api/v1/tickets/{ticket.id}/comments/", json={"content": "Bloqueado"}).status_code == (
        404 if state == "deleted" else 400
    )
    db.expire_all()
    assert db.get(Comment, comment.id).version == 1


def test_deleted_content_never_leaks_in_archive_or_legacy_service(client, db, discussion):
    owner, _, admin, ticket, comment = discussion
    login(client, owner.email)
    assert mutate(client, ticket.id, comment.id, "delete").status_code == 204
    login(client, admin.email)
    item = comment_item(client, ticket.id)
    assert item["is_deleted"] is True and item["content"] is None
    assert not item["can_edit"] and not item["can_delete"]
    for path in ("/api/v1/admin/notification-events", "/api/v1/admin/ticket-events"):
        response = client.get(path)
        assert response.status_code == 200, response.text
        assert "Original reservado" not in response.text
    db.expire_all()
    ticket.deleted_at = datetime.now(timezone.utc)
    ticket.status = "cancelled"
    db.commit()
    for actor in (owner, admin):
        login(client, actor.email)
        response = client.get(f"/api/v1/tickets/{ticket.id}/deleted/timeline")
        assert response.status_code == 200, response.text
        assert "Original reservado" not in response.text
        item = next(item for item in response.json() if item["type"] == "comment")
        assert item["content"] is None and item["is_deleted"] is True
        assert not item["can_edit"] and not item["can_delete"]
    legacy = get_ticket_timeline(db, ticket.id)
    assert "Original reservado" not in str(legacy)
    assert all(not item.get("can_edit") and not item.get("can_delete") for item in legacy)


@pytest.mark.parametrize("content", ["", " \n\t ", "x" * 251, None, "<script>x</script>", "a\x00b"])
def test_invalid_content_does_not_change_comment(client, db, discussion, content):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)
    response = client.patch(f"/api/v1/tickets/{ticket.id}/comments/{comment.id}", json={"content": content, "version": 1})
    assert response.status_code == 422, response.text
    db.expire_all()
    assert db.get(Comment, comment.id).version == 1


@pytest.mark.parametrize("version", [None, 0, -1, True, "1", 1.5])
def test_patch_requires_strict_positive_version(client, discussion, version):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)
    assert mutate(client, ticket.id, comment.id, "patch", version=version).status_code == 422


@pytest.mark.parametrize("query", ["", "?version=0", "?version=-1", "?version=true", "?version=1.5", "?version=abc", "?version=1.0", "?version=1e0", "?version=+1"])
def test_delete_requires_positive_version(client, discussion, query):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)
    assert client.delete(f"/api/v1/tickets/{ticket.id}/comments/{comment.id}{query}").status_code == 422


@pytest.mark.parametrize("field,value", [
    ("user_id", 100), ("ticket_id", 100), ("deleted_by_id", 100),
    ("deleted_at", "2026-01-01T00:00:00"), ("edited_at", None), ("is_deleted", True),
])
def test_patch_rejects_client_metadata(client, discussion, field, value):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)
    assert client.patch(f"/api/v1/tickets/{ticket.id}/comments/{comment.id}", json={
        "content": "Texto", "version": 1, field: value,
    }).status_code == 422


def test_missing_patch_fields_and_creation_metadata(client, discussion):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)
    path = f"/api/v1/tickets/{ticket.id}/comments/{comment.id}"
    for body in ({"content": "Texto"}, {"version": 1}, {}):
        assert client.patch(path, json=body).status_code == 422
    for field in ("user_id", "deleted_by_id", "version", "edited_at", "deleted_at", "is_deleted"):
        assert client.post(f"/api/v1/tickets/{ticket.id}/comments/", json={"content": "Texto", field: 1}).status_code == 422
    # Preserve the optional legacy ticket_id, but the URL is authoritative.
    created = client.post(f"/api/v1/tickets/{ticket.id}/comments/", json={"content": "x" * 250, "ticket_id": 999})
    assert created.status_code == 201 and created.json()["ticket_id"] == ticket.id


@pytest.mark.parametrize("method", ["patch", "delete"])
@pytest.mark.parametrize("guard", ["anonymous", "missing-csrf", "wrong-csrf", "untrusted-origin", "revoked-session", "inactive", "unverified"])
def test_security_guards(client, db, discussion, method, guard):
    owner, _, _, ticket, comment = discussion
    headers = {}
    if guard != "anonymous":
        login(client, owner.email)
    if guard == "missing-csrf":
        client.headers.pop(policy.CSRF_HEADER_NAME)
    elif guard == "wrong-csrf":
        headers[policy.CSRF_HEADER_NAME] = "wrong-token"
    elif guard == "untrusted-origin":
        headers["Origin"] = "https://untrusted.invalid"
    elif guard == "revoked-session":
        owner.session_version += 1
    elif guard == "inactive":
        owner.is_active = False
    elif guard == "unverified":
        owner.email_verified = False
    db.commit()
    response = mutate(client, ticket.id, comment.id, method, headers=headers)
    assert response.status_code in (401, 403), response.text
    db.expire_all()
    assert db.get(Comment, comment.id).version == 1
    assert db.query(AuditEvent).filter(AuditEvent.target_type == "comment").count() == 0


@pytest.mark.parametrize("change", ["closed", "cancelled", "archived", "deleted", "technician", "owner", "version", "removed"])
@pytest.mark.parametrize("method", ["patch", "delete"])
def test_ticket_guard_rejects_changed_snapshot(db, discussion, monkeypatch, change, method):
    owner, tech, admin, ticket, comment = discussion
    # Keep the pre-change ORM snapshot, simulating a concurrent committed update.
    values = {"status": change}
    if change == "deleted":
        values = {"deleted_at": datetime.now(timezone.utc)}
    elif change == "technician":
        values = {"technician_id": admin.id}
        comment.user_id = tech.id
        db.flush()
    elif change == "owner":
        values = {"user_id": admin.id}
    actor = tech if change == "technician" else owner
    db.commit()
    # Load the snapshot before another connection commits the conflicting state.
    ticket_id, comment_id = ticket.id, comment.id
    _ = ticket.status, ticket.user_id, ticket.technician_id, comment.user_id, comment.version
    with SessionLocal() as concurrent:
        if change in {"version", "removed"}:
            values = {"version": 2} if change == "version" else {"deleted_at": datetime.now(timezone.utc)}
            concurrent.query(Comment).filter_by(id=comment_id).update(values, synchronize_session=False)
        else:
            concurrent.query(Ticket).filter_by(id=ticket_id).update(values, synchronize_session=False)
        concurrent.commit()
    monkeypatch.setattr(comments, "_get_comment_for_mutation", lambda *_: (ticket, comment))
    with pytest.raises(CommentConflict):
        operation = comments.update_comment_service if method == "patch" else comments.delete_comment_service
        operation(db=db, ticket_id=ticket.id, comment_id=comment.id, version=1,
                  current_user=actor, **({"content": "Nao salvar"} if method == "patch" else {}))
    db.expire_all()
    assert db.get(Comment, comment.id).version == (2 if change == "version" else 1)
    assert db.query(AuditEvent).filter(AuditEvent.target_type == "comment").count() == 0


@pytest.mark.parametrize("actions", [("edit", "edit"), ("edit", "delete"), ("delete", "delete")])
def test_real_concurrent_mutations_have_one_winner(db, discussion, monkeypatch, actions):
    owner, _, _, ticket, comment = discussion
    ticket_id, comment_id, actor_id = ticket.id, comment.id, owner.id
    barrier = Barrier(2)
    original = comments._get_comment_for_mutation

    def synchronized_read(*args):
        found = original(*args)
        barrier.wait(timeout=15)
        return found

    monkeypatch.setattr(comments, "_get_comment_for_mutation", synchronized_read)

    def run(action):
        with SessionLocal() as session:
            kwargs = dict(db=session, ticket_id=ticket_id, comment_id=comment_id, version=1,
                          current_user=session.get(User, actor_id))
            try:
                if action == "edit":
                    comments.update_comment_service(content="Vencedor", **kwargs)
                else:
                    comments.delete_comment_service(**kwargs)
                return True
            except CommentConflict:
                session.rollback()
                return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(run, action) for action in actions]
        assert sum(job.result(timeout=30) for job in jobs) == 1
    db.expire_all()
    assert db.get(Comment, comment_id).version == 2
    assert db.query(AuditEvent).filter_by(target_type="comment", target_id=comment_id).count() == 1
    assert db.query(TicketEvent).filter_by(ticket_id=ticket_id, event_type="COMMENTED").count() == 1


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_failed_audit_rolls_back_mutation(client, db, discussion, monkeypatch, method):
    owner, _, _, ticket, comment = discussion
    login(client, owner.email)

    def fail_audit(*args, **kwargs):
        raise RuntimeError("Simulated storage failure")

    monkeypatch.setattr(comments, "record_audit_event", fail_audit)
    isolated = client.__class__(client.app, raise_server_exceptions=False)
    isolated.cookies.update(client.cookies)
    isolated.headers.update(client.headers)
    assert mutate(isolated, ticket.id, comment.id, method).status_code == 500
    db.expire_all()
    stored = db.get(Comment, comment.id)
    assert stored.version == 1 and stored.content == "Original reservado" and stored.deleted_at is None
