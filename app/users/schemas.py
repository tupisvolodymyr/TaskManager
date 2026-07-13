from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models import UserRole


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: UserRole
    balance: Decimal
    reserved: Decimal

class RoleUpdate(BaseModel):
    role: UserRole
