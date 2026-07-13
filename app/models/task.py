import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Column,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TaskStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


task_responses = Table(
    "task_responses",
    Base.metadata,
    Column("task_id", ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    reward: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[TaskStatus] = mapped_column(SAEnum(TaskStatus), default=TaskStatus.OPEN)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    executor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    author: Mapped["User"] = relationship(
        back_populates="created_tasks", foreign_keys=[author_id]
    )
    executor: Mapped["User | None"] = relationship(
        back_populates="assigned_tasks", foreign_keys=[executor_id]
    )
    responders: Mapped[list["User"]] = relationship(
        secondary=task_responses, back_populates="responded_tasks"
    )
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="task")