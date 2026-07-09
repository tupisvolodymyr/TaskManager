import asyncio
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.database import async_session
from app.models import User, UserRole


async def main(email: str, password: str) -> None:
    async with async_session() as db:
        user = await db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                hashed_password=hash_password(password),
                role=UserRole.MANAGER,
            )
            db.add(user)
        else:
            user.role = UserRole.MANAGER
        await db.commit()
        print(f"Manager ready: {email}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.create_manager <email> <password>")
        raise SystemExit(1)
    asyncio.run(main(sys.argv[1], sys.argv[2]))