from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, DateTime, func, Numeric, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.config import settings, RechargeStatus


class RechargeOrder(Base):
    __tablename__ = "recharge_orders"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    business_no: Mapped[str] = mapped_column(
        String(64), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="充值业务单号，用于幂等"
    )
    order_no: Mapped[str] = mapped_column(
        String(32), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="系统订单号"
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), 
        nullable=False,
        index=True
    )
    store_id: Mapped[str] = mapped_column(
        String(32), 
        nullable=True,
        comment="门店ID"
    )
    store_name: Mapped[str] = mapped_column(
        String(100), 
        nullable=True,
        comment="门店名称"
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        nullable=False,
        comment="充值金额"
    )
    status: Mapped[str] = mapped_column(
        String(20), 
        default=RechargeStatus.PENDING, 
        nullable=False,
        index=True,
        comment="订单状态：pending/paid"
    )
    
    payment_channel: Mapped[str] = mapped_column(
        String(32), 
        nullable=True,
        default="mock",
        comment="支付渠道"
    )
    payment_no: Mapped[str] = mapped_column(
        String(64), 
        nullable=True,
        comment="第三方支付单号"
    )
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        nullable=True,
        comment="支付时间"
    )
    
    remark: Mapped[str] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    member: Mapped["User"] = relationship("User", back_populates="recharge_orders")
    
    __table_args__ = (
        UniqueConstraint("business_no", name="uq_recharge_order_business_no"),
    )
    
    def __repr__(self):
        return f"<RechargeOrder(id={self.id}, order_no={self.order_no}, status={self.status})>"
