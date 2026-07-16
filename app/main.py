from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.router import router as auth_router
from app.database import get_db
from app.tasks.router import router as tasks_router
from app.users.router import router as users_router
from app.wallet.router import router as wallet_router

app = FastAPI(title="TaskManager")

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(tasks_router)
app.include_router(wallet_router)



@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
async def health_db(db: AsyncSession = Depends(get_db)):
    await db.execute(text("SELECT 1"))
    return {"db": "ok"}

