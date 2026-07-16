from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.users.schemas import UserRead
from app.wallet import service
from app.wallet.schemas import DepositRequest

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.post("/deposit", response_model=UserRead)
async def deposit(
    data: DepositRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service.deposit(current_user, data.amount)
    await db.commit()
    await db.refresh(current_user)
    return current_user