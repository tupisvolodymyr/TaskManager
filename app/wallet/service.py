from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Task, Transaction, TransactionType, User


def deposit(user: User, amount: Decimal) -> None:
    user.balance += amount


def freeze(db: AsyncSession, manager: User, task: Task) -> None:
    if manager.balance < task.reward:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance",
        )
    manager.balance -= task.reward
    manager.reserved += task.reward
    db.add(
        Transaction(
            amount=task.reward,
            type=TransactionType.FREEZE,
            user=manager,
            task=task,
        )
    )


def payout(db: AsyncSession, manager: User, executor: User, task: Task) -> None:
    manager.reserved -= task.reward
    executor.balance += task.reward
    db.add(
        Transaction(
            amount=task.reward,
            type=TransactionType.PAYOUT,
            user=executor,
            task=task,
        )
    )


def refund(db: AsyncSession, manager: User, task: Task) -> None:
    manager.reserved -= task.reward
    manager.balance += task.reward
    db.add(
        Transaction(
            amount=task.reward,
            type=TransactionType.REFUND,
            user=manager,
            task=task,
        )
    )