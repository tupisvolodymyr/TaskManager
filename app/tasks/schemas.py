from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models import TaskStatus


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    reward: Decimal = Field(gt=0)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    reward: Decimal
    status: TaskStatus
    created_at: datetime
    author_id: int
    executor_id: int | None


class TaskList(BaseModel):
    total: int
    items: list[TaskRead]


class AssignRequest(BaseModel):
    executor_id: int