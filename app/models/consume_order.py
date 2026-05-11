from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, DateTime, func, Numeric, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.config import settings, ConsumeStatus


class ConsumeOrder(Base):
    __tablename__ = "consume_orders"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    business_no: Mapped[str] = mapped_column(
        String(64), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="消费业务单号，用于幂等（POS传入）"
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
        nullable=False,
        comment="门店ID"
    )
    store_name: Mapped[str] = mapped_column(
        String(100), 
        nullable=False,
        comment="门店名称"
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        nullable=False,
        comment="消费金额"
    )
    status: Mapped[str] = mapped_column(
        String(20), 
        default=ConsumeStatus.PAID, 
        nullable=False,
        index=True,
        comment="订单状态：paid/refunded"
    )
    
    goods_name: Mapped[str] = mapped_column(
        String(255), 
        nullable=True,
        comment="商品名称/消费描述"
    )
    pos_no: Mapped[str] = mapped_column(
        String(32), 
        nullable=True,
        comment="POS机编号"
    )
    
    refund_amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        default=Decimal("0.00"), 
        nullable=False,
        comment="已退款金额"
    )
    refund_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        nullable=True,
        comment="退款时间"
    )
    refund_remark: Mapped[str] = mapped_column(Text, nullable=True)
    
    remark: Mapped[str] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    member: Mapped["User"] = relationship("User", back_populates="consume_orders")
    
    __table_args__ = (
        UniqueConstraint("business_no", name="uq_consume_order_business_no"),
    )
    
    def __repr__(self):
        return f"<ConsumeOrder(id={self.id}, order_no={self.order_no}, status={self.status})>"
