from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, DateTime, func, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.config import UserRole


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default=UserRole.MEMBER, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    member_account: Mapped["MemberAccount"] = relationship(
        "MemberAccount", 
        back_populates="user", 
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    recharge_orders: Mapped[list["RechargeOrder"]] = relationship(
        "RechargeOrder", 
        back_populates="member",
        foreign_keys="RechargeOrder.member_id"
    )
    
    consume_orders: Mapped[list["ConsumeOrder"]] = relationship(
        "ConsumeOrder", 
        back_populates="member",
        foreign_keys="ConsumeOrder.member_id"
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"
