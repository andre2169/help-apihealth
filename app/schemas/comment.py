from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from datetime import datetime
from typing import Optional

from app.schemas.validators import validate_long_text

class CommentContent(BaseModel):
    content: str = Field(min_length=1, max_length=250)

    model_config = ConfigDict(extra="forbid")

    @field_validator("content", mode="before")
    @classmethod
    def clean_content(cls, value):
        return validate_long_text(value, field_name="Comentário", required=True, max_length=250)


class CommentCreate(CommentContent):
    ticket_id: Optional[int] = None


class CommentUpdate(CommentContent):
    version: int = Field(ge=1, strict=True)


class CommentResponse(BaseModel):
    id: int
    content: Optional[str]
    user_id: int
    ticket_id: int
    created_at: datetime
    version: int = Field(ge=1)
    edited_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    is_deleted: bool = False
    can_edit: bool = False
    can_delete: bool = False

    @model_validator(mode="after")
    def redact_deleted_content(self):
        if self.deleted_at is not None or self.is_deleted:
            self.is_deleted = True
            self.content = None
            self.can_edit = self.can_delete = False
        return self

    model_config = ConfigDict(from_attributes=True)
