from decimal import Decimal
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://member_user:member_password@localhost:5432/member_system"
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://member_user:member_password@localhost:5432/member_system"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    JWT_SECRET_KEY: str = "your-super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    DECIMAL_PRECISION: int = 18
    DECIMAL_SCALE: int = 2
    
    STORE_ID: str = "STORE_001"
    STORE_NAME: str = "朝阳旗舰店"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


class RechargeStatus:
    PENDING = "pending"
    PAID = "paid"
    
    ALL_VALUES = [PENDING, PAID]


class ConsumeStatus:
    PAID = "paid"
    REFUNDED = "refunded"
    
    ALL_VALUES = [PAID, REFUNDED]


class LedgerType:
    RECHARGE = "recharge"
    CONSUME = "consume"
    REFUND = "refund"
    
    ALL_VALUES = [RECHARGE, CONSUME, REFUND]


class UserRole:
    MEMBER = "member"
    STAFF = "staff"
    ADMIN = "admin"
    
    ALL_VALUES = [MEMBER, STAFF, ADMIN]
