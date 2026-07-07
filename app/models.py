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



class UserRole(str, enum.Enum):
    MANAGER = "manager"
    EXECUTOR = "executor"


class TaskStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class TransactionType(str, enum.Enum):
    FREEZE = "freeze"
    PAYOUT = "payout"
    REFUND = "refund"


task_responses = Table(
    "task_responses",
    Base.metadata,
    Column("task_id", ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.EXECUTOR)
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    reserved: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    created_tasks: Mapped[list["Task"]] = relationship(
        back_populates="author", foreign_keys="Task.author_id"
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(
        back_populates="executor", foreign_keys="Task.executor_id"
    )
    responded_tasks: Mapped[list["Task"]] = relationship(
        secondary=task_responses, back_populates="responders"
    )
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="user")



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



class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    type: Mapped[TransactionType] = mapped_column(SAEnum(TransactionType))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"))

    user: Mapped["User"] = relationship(back_populates="transactions")
    task: Mapped["Task | None"] = relationship(back_populates="transactions")
