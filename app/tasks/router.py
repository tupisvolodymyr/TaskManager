from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.database import get_db
from app.models import Task, TaskStatus, User, UserRole, task_responses
from app.tasks.schemas import AssignRequest, TaskCreate, TaskList, TaskRead
from app.users.schemas import UserRead
from app.wallet import service as wallet

router = APIRouter(prefix="/tasks", tags=["tasks"])



@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.MANAGER)),
):
    task = Task(
        title=data.title,
        description=data.description,
        reward=data.reward,
        author_id=current_user.id,
    )
    db.add(task)
    wallet.freeze(db, current_user, task)
    await db.commit()
    await db.refresh(task)
    return task


@router.get("", response_model=TaskList)
async def list_tasks(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    author_id: int | None = None,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = select(Task)
    if status_filter is not None:
        query = query.where(Task.status == status_filter)
    if author_id is not None:
        query = query.where(Task.author_id == author_id)
    if created_after is not None:
        query = query.where(Task.created_at >= created_after)
    if created_before is not None:
        query = query.where(Task.created_at <= created_before)

    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    query = query.order_by(Task.created_at.desc()).limit(limit).offset(offset)
    result = await db.scalars(query)
    items = result.all()

    return TaskList(total=total, items=items)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.post("/{task_id}/assign", response_model=TaskRead)
async def assign_executor(
    task_id: int,
    data: AssignRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.MANAGER)),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your task")
    if task.status != TaskStatus.OPEN:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is not open")

    responded = await db.scalar(
        select(task_responses.c.user_id).where(
            task_responses.c.task_id == task_id,
            task_responses.c.user_id == data.executor_id,
        )
    )
    if responded is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User did not respond to this task",
        )

    task.executor_id = data.executor_id
    task.status = TaskStatus.IN_PROGRESS
    await db.commit()
    await db.refresh(task)
    return task


@router.post("/{task_id}/submit", response_model=TaskRead)
async def submit_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.EXECUTOR)),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.executor_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the assigned executor",
        )
    if task.status != TaskStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not in progress",
        )

    task.status = TaskStatus.SUBMITTED
    await db.commit()
    await db.refresh(task)
    return task


@router.post("/{task_id}/respond", status_code=status.HTTP_201_CREATED)
async def respond_to_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.EXECUTOR)),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.status != TaskStatus.OPEN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not open for responses",
        )

    already = await db.scalar(
        select(task_responses.c.user_id).where(
            task_responses.c.task_id == task_id,
            task_responses.c.user_id == current_user.id,
        )
    )
    if already is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already responded",
        )

    await db.execute(
        insert(task_responses).values(task_id=task_id, user_id=current_user.id)
    )
    await db.commit()
    return {"detail": "Responded", "task_id": task_id, "user_id": current_user.id}


@router.get("/{task_id}/responders", response_model=list[UserRead])
async def list_responders(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    result = await db.scalars(
        select(User)
        .join(task_responses, User.id == task_responses.c.user_id)
        .where(task_responses.c.task_id == task_id)
    )
    return result.all()


@router.post("/{task_id}/approve", response_model=TaskRead)
async def approve_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.MANAGER)),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your task")
    if task.status != TaskStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is not submitted")

    executor = await db.get(User, task.executor_id)
    wallet.payout(db, current_user, executor, task)
    task.status = TaskStatus.APPROVED
    await db.commit()
    await db.refresh(task)
    return task


@router.post("/{task_id}/reject", response_model=TaskRead)
async def reject_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.MANAGER)),
):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your task")
    if task.status != TaskStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is not submitted")

    wallet.refund(db, current_user, task)
    task.status = TaskStatus.REJECTED
    await db.commit()
    await db.refresh(task)
    return task