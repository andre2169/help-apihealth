from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BeforeValidator
from sqlalchemy.orm import Session

from app.deps import get_db
from app.core.permissions import require_user

from app.schemas.comment import CommentCreate, CommentResponse, CommentUpdate
from app.db.models.user import User

from app.services.tickets.comments import (
    create_comment_service, update_comment_service, delete_comment_service,
)
from app.services.tickets.access import comment_capabilities
from app.core.exceptions import (
    TicketNotFound,
    TicketInvalidStatus,
    TicketPermissionDenied,
    CommentNotFound,
    CommentConflict,
)

router = APIRouter(
    prefix="/tickets/{ticket_id}/comments",
    tags=["Comments"],
    dependencies=[Depends(require_user)],
)


def _comment_response(comment, current_user):
    return CommentResponse.model_validate(comment).model_copy(update=comment_capabilities(
        user=current_user, ticket=comment.ticket, comment=comment,
    ))


def _validate_version_query(value):
    if not isinstance(value, str) or not value.isascii() or not value.isdecimal():
        raise ValueError("A versao deve ser um inteiro positivo")
    return value


def _http_error(exc: Exception):
    if isinstance(exc, CommentNotFound):
        raise HTTPException(status_code=404, detail="Comentário não encontrado")
    if isinstance(exc, CommentConflict):
        raise HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, TicketNotFound):
        raise HTTPException(
            status_code=404,
            detail="Ticket não encontrado",
        )
    if isinstance(exc, TicketInvalidStatus):
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
    if isinstance(exc, TicketPermissionDenied):
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        )
    raise exc


@router.post(
    "/",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    ticket_id: int,
    comment_in: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user),
):
    try:
        comment = create_comment_service(
            db=db,
            ticket_id=ticket_id,
            content=comment_in.content,
            current_user=current_user,
        )
        return _comment_response(comment, current_user)
    except Exception as e:
        _http_error(e)


@router.patch("/{comment_id}", response_model=CommentResponse)
def update_comment(
    ticket_id: int,
    comment_id: int,
    comment_in: CommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user),
):
    try:
        comment = update_comment_service(
            db=db, ticket_id=ticket_id, comment_id=comment_id,
            content=comment_in.content, version=comment_in.version,
            current_user=current_user,
        )
        return _comment_response(comment, current_user)
    except Exception as exc:
        _http_error(exc)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    ticket_id: int,
    comment_id: int,
    version: Annotated[int, Query(ge=1), BeforeValidator(_validate_version_query)],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user),
):
    try:
        delete_comment_service(
            db=db, ticket_id=ticket_id, comment_id=comment_id,
            version=version, current_user=current_user,
        )
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except Exception as exc:
        _http_error(exc)
