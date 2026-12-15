from sqlalchemy import CheckConstraint, Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (CheckConstraint("version >= 1", name="ck_comments_version"),)

    id = Column(Integer, primary_key=True, index=True)

    content = Column(Text, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False, index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    version = Column(Integer, nullable=False, default=1, server_default="1")
    edited_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    deleted_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    # Relacionamentos
    author = relationship("User", back_populates="comments", foreign_keys=[user_id])
    ticket = relationship("Ticket", back_populates="comments")
