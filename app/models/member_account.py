from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, DateTime, func, Numeric, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.config import settings


class MemberAccount(Base):
    __tablename__ = "member_accounts"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), 
        unique=True, 
        nullable=False,
        index=True
    )
    member_no: Mapped[str] = mapped_column(
        String(32), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="会员卡号/编号"
    )
    balance: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        default=Decimal("0.00"), 
        nullable=False,
        comment="当前余额"
    )
    total_recharge: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        default=Decimal("0.00"), 
        nullable=False,
        comment="累计充值金额"
    )
    total_consume: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        default=Decimal("0.00"), 
        nullable=False,
        comment="累计消费金额"
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    user: Mapped["User"] = relationship("User", back_populates="member_account")
    ledgers: Mapped[list["AccountLedger"]] = relationship("AccountLedger", back_populates="member_account")
    
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_member_account_user_id"),
    )
    
    def __repr__(self):
        return f"<MemberAccount(id={self.id}, member_no={self.member_no}, balance={self.balance})>"
