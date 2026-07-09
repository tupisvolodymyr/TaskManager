import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Enum as SAEnum, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.task import task_responses


class UserRole(str, enum.Enum):
    MANAGER = "manager"
    EXECUTOR = "executor"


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