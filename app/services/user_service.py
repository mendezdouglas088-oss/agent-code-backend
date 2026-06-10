from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.core.security import hash_password, verify_password
from app.schemas.user import UserCreate, UserUpdate


class UserService:

    @staticmethod
    async def create(db: AsyncSession, data: UserCreate) -> User:
        # Verificar email único
        existing = await db.execute(select(User).where(User.email == data.email))
        if existing.scalar_one_or_none():
            from fastapi import HTTPException, status
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail="El email ya está registrado")

        # Verificar username único
        existing_u = await db.execute(select(User).where(User.username == data.username))
        if existing_u.scalar_one_or_none():
            from fastapi import HTTPException, status
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail="El nombre de usuario ya existe")
        print("DATA", data)
        user = User(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: int) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> User | None:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_username(db: AsyncSession, username: str) -> User | None:
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    @staticmethod
    async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
        if '@' in email:
            user = await UserService.get_by_email(db, email)
        else:
            user = await UserService.get_by_username(db, email)  # Here, 'email' actually contains the username
        if not user or not verify_password(password, user.hashed_password):
            return None
        return user

    @staticmethod
    async def update(db: AsyncSession, user: User, data: UserUpdate) -> User:
        if data.email is not None:
            user.email = data.email
        if data.username is not None:
            user.username = data.username
        if data.password is not None:
            user.hashed_password = hash_password(data.password)
        await db.flush()
        await db.refresh(user)
        return user

    @staticmethod
    async def delete(db: AsyncSession, user: User) -> None:
        await db.delete(user)
        await db.flush()
