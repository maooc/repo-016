from datetime import timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.core.security import verify_password, create_access_token
from app.config import settings


class AuthService:
    @staticmethod
    async def authenticate(
        session: AsyncSession,
        username: str,
        password: str
    ) -> Optional[User]:
        result = await session.execute(
            select(User).where(User.username == username)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        if not verify_password(password, user.password_hash):
            return None
        
        return user
    
    @staticmethod
    def create_token(user: User) -> str:
        access_token = create_access_token(
            subject=user.id,
            expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return access_token
