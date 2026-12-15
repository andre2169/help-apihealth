from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator



class TimelineAuthor(BaseModel):
    id: int
    name: str
    role: str
    avatar_image: Optional[str] = None


class TimelineItem(BaseModel):
    id: int
    type: Literal["event", "comment"]
    created_at: datetime

    # event
    event_type: Optional[str] = None
    from_status: Optional[str] = None
    to_status: Optional[str] = None

    # comment
    content: Optional[str] = None
    version: Optional[int] = Field(default=None, ge=1)
    edited_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    is_deleted: bool = False
    can_edit: bool = False
    can_delete: bool = False

    author: TimelineAuthor

    model_config = ConfigDict(exclude_none=True)

    @model_validator(mode="after")
    def redact_deleted_content(self):
        if self.deleted_at is not None or self.is_deleted:
            self.is_deleted = True
            self.content = None
            self.can_edit = self.can_delete = False
        return self
