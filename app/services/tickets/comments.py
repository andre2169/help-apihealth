from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models.comment import Comment
from app.db.models.ticket import Ticket
from app.db.models.user import User

from app.core.exceptions import (
    TicketNotFound,
    TicketInvalidStatus,
    TicketPermissionDenied,
    CommentNotFound,
    CommentConflict,
)
from app.core.events import create_ticket_event
from app.services.audit.events import record_audit_event
from app.services.notifications.service import create_notifications_for_event
from app.services.tickets.access import (
    COMMENT_READ_ONLY_STATUSES,
    comment_capabilities,
    has_comment_ticket_access,
    is_comment_ticket_writable,
)


def create_comment_service(
    *,
    db: Session,
    ticket_id: int,
    content: str,
    current_user: User,
) -> Comment:
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None))
        .first()
    )

    if not ticket:
        raise TicketNotFound()

    if not is_comment_ticket_writable(ticket):
        raise TicketInvalidStatus(
            "Ticket somente leitura não permite comentários"
        )

    if not has_comment_ticket_access(user=current_user, ticket=ticket):
        raise TicketPermissionDenied(
            "Você não pode comentar neste ticket"
        )

    comment = Comment(
        content=content,
        user_id=current_user.id,
        ticket_id=ticket.id,
    )

    db.add(comment)
    db.flush()

    event = create_ticket_event(
        db=db,
        ticket_id=ticket.id,
        user_id=current_user.id,
        event_type="COMMENTED",
    )
    record_audit_event(
        db,
        actor_id=current_user.id,
        action="ticket.comment_created",
        target_type="ticket",
        target_id=ticket.id,
        details={"comment_id": comment.id, "version": comment.version},
    )
    create_notifications_for_event(
        db=db,
        ticket=ticket,
        event=event,
        actor=current_user,
    )

    db.commit()
    db.refresh(comment)

    return comment


def _get_comment_for_mutation(db, ticket_id, comment_id, current_user):
    # Serialize with ticket updates on databases supporting row locks. SQLite
    # also checks the ticket snapshot in the atomic comment UPDATE below.
    ticket = (
        db.query(Ticket)
        .filter(Ticket.id == ticket_id, Ticket.deleted_at.is_(None))
        .populate_existing()
        .with_for_update()
        .first()
    )
    if ticket is None:
        raise TicketNotFound()
    if not has_comment_ticket_access(user=current_user, ticket=ticket):
        raise TicketPermissionDenied("Você não pode alterar comentários neste ticket")
    comment = db.query(Comment).filter(
        Comment.id == comment_id, Comment.ticket_id == ticket_id,
    ).populate_existing().first()
    if comment is None:
        raise CommentNotFound()
    return ticket, comment


def _mutate_comment(*, db, ticket_id, comment_id, version, current_user, deleting, content=None):
    ticket, comment = _get_comment_for_mutation(db, ticket_id, comment_id, current_user)
    if comment.user_id != current_user.id and (not deleting or current_user.role != "admin"):
        raise TicketPermissionDenied("Você não pode alterar este comentário")
    if comment.deleted_at is not None or comment.version != version:
        raise CommentConflict("Comentário alterado ou removido. Atualize a timeline.")
    if not is_comment_ticket_writable(ticket):
        raise TicketInvalidStatus("Ticket somente leitura não permite alterar comentários")

    capabilities = comment_capabilities(user=current_user, ticket=ticket, comment=comment)
    if not capabilities["can_delete" if deleting else "can_edit"]:
        raise TicketPermissionDenied("Você não pode alterar este comentário")

    # Guard the ticket's state AND association in the same statement as the
    # version check. Never let a stale ORM object authorize a later write.
    ticket_guard = db.query(Ticket.id).filter(
        Ticket.id == ticket_id,
        Ticket.deleted_at.is_(None),
        Ticket.status.notin_(COMMENT_READ_ONLY_STATUSES),
        Ticket.status == ticket.status,
        Ticket.user_id == ticket.user_id,
        Ticket.technician_id.is_(None) if ticket.technician_id is None
        else Ticket.technician_id == ticket.technician_id,
    ).exists()
    now = datetime.now(timezone.utc)
    values = {"version": Comment.version + 1}
    if deleting:
        values.update(content="Comentário removido", deleted_at=now, deleted_by_id=current_user.id)
    else:
        values.update(content=content, edited_at=now)
    updated = db.query(Comment).filter(
        Comment.id == comment_id,
        Comment.ticket_id == ticket_id,
        Comment.user_id == comment.user_id,
        Comment.version == version,
        Comment.deleted_at.is_(None),
        ticket_guard,
    ).update(values, synchronize_session=False)
    if updated != 1:
        db.rollback()
        raise CommentConflict("Comentário ou ticket alterado. Atualize a timeline.")

    record_audit_event(
        db,
        actor_id=current_user.id,
        action="ticket.comment_deleted" if deleting else "ticket.comment_edited",
        target_type="comment",
        target_id=comment_id,
        details={"ticket_id": ticket_id, "comment_id": comment_id, "version": version + 1},
    )
    db.commit()
    if not deleting:
        db.refresh(comment)
        return comment


def update_comment_service(*, db, ticket_id, comment_id, content, version, current_user):
    return _mutate_comment(
        db=db, ticket_id=ticket_id, comment_id=comment_id, content=content,
        version=version, current_user=current_user, deleting=False,
    )


def delete_comment_service(*, db, ticket_id, comment_id, version, current_user):
    _mutate_comment(
        db=db, ticket_id=ticket_id, comment_id=comment_id,
        version=version, current_user=current_user, deleting=True,
    )
