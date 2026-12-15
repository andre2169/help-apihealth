from app.db.models.ticket_event import TicketEvent
from app.db.models.comment import Comment
from app.db.models.ticket import Ticket
from sqlalchemy import case
from app.db.models.user import User
from app.services.tickets.access import comment_capabilities

def get_ticket_timeline(db, ticket_id: int, current_user=None):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).populate_existing().first()
    events = (
        db.query(
            TicketEvent.id,
            TicketEvent.event_type.label("action"),
            TicketEvent.from_status,
            TicketEvent.to_status,  
            TicketEvent.created_at,
            User.id.label("user_id"),
            User.name.label("user_name"),
            User.role.label("user_role"),
            User.avatar_image.label("user_avatar_image"),
        )
        .join(User, User.id == TicketEvent.user_id)
        .filter(
            TicketEvent.ticket_id == ticket_id,
            TicketEvent.event_type != "COMMENTED",
        )
        .all()
    )


    comments = (
        db.query(
            Comment.id,
            case((Comment.deleted_at.is_(None), Comment.content), else_=None).label("content"),
            Comment.created_at,
            Comment.version,
            Comment.edited_at,
            Comment.deleted_at,
            User.id.label("user_id"),
            User.name.label("user_name"),
            User.role.label("user_role"),
            User.avatar_image.label("user_avatar_image"),
        )
        .join(User, User.id == Comment.user_id)
        .filter(Comment.ticket_id == ticket_id)
        .all()
    )

    timeline = []

    for event in events:
        timeline.append({
            "type": "event",
            "id": event.id,
            "event_type": event.action,
            "from_status": event.from_status,
            "to_status": event.to_status,
            "created_at": event.created_at,
            "author": {
                "id": event.user_id,
                "name": event.user_name,
                "role": event.user_role,
                "avatar_image": event.user_avatar_image,
            }
        })


    for comment in comments:
        timeline.append({
            "type": "comment",
            "id": comment.id,  
            "content": comment.content,
            "created_at": comment.created_at,
            "version": comment.version,
            "edited_at": comment.edited_at,
            "deleted_at": comment.deleted_at,
            "is_deleted": comment.deleted_at is not None,
            **comment_capabilities(user=current_user, ticket=ticket, comment=comment),
            "author": {
                "id": comment.user_id,
                "name": comment.user_name,
                "role": comment.user_role,
                "avatar_image": comment.user_avatar_image,
            }
        })

    # Ordenar tudo por data
    timeline.sort(key=lambda item: item["created_at"])

    return timeline
