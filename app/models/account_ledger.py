from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, DateTime, func, Numeric, ForeignKey, Text, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.config import settings, LedgerType


class AccountLedger(Base):
    __tablename__ = "account_ledgers"
    __table_args__ = (
        UniqueConstraint("business_no", name="uq_account_ledger_business_no"),
        CheckConstraint(
            "CASE WHEN ledger_type = 'recharge' THEN amount > 0 "
            "WHEN ledger_type = 'consume' THEN amount < 0 "
            "WHEN ledger_type = 'refund' THEN amount > 0 "
            "ELSE true END",
            name="ck_ledger_amount_direction"
        ),
        CheckConstraint(
            "CASE WHEN ledger_type = 'recharge' THEN recharge_order_id IS NOT NULL AND consume_order_id IS NULL "
            "WHEN ledger_type = 'consume' THEN consume_order_id IS NOT NULL AND recharge_order_id IS NULL "
            "WHEN ledger_type = 'refund' THEN consume_order_id IS NOT NULL AND recharge_order_id IS NULL "
            "ELSE true END",
            name="ck_ledger_order_id_correctness"
        ),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    member_account_id: Mapped[int] = mapped_column(
        ForeignKey("member_accounts.id"), 
        nullable=False,
        index=True
    )
    
    business_no: Mapped[str] = mapped_column(
        String(64), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="业务单号，用于幂等"
    )
    ledger_type: Mapped[str] = mapped_column(
        String(20), 
        nullable=False,
        index=True,
        comment="流水类型：recharge/consume/refund"
    )
    
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        nullable=False,
        comment="变动金额（正数为增加，负数为减少）"
    )
    balance_before: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        nullable=False,
        comment="变动前余额"
    )
    balance_after: Mapped[Decimal] = mapped_column(
        Numeric(precision=settings.DECIMAL_PRECISION, scale=settings.DECIMAL_SCALE), 
        nullable=False,
        comment="变动后余额"
    )
    
    recharge_order_id: Mapped[int] = mapped_column(
        ForeignKey("recharge_orders.id", ondelete="SET NULL"), 
        nullable=True,
        index=True,
        comment="关联充值订单ID（充值流水用）"
    )
    consume_order_id: Mapped[int] = mapped_column(
        ForeignKey("consume_orders.id", ondelete="SET NULL"), 
        nullable=True,
        index=True,
        comment="关联消费订单ID（消费/退款流水用）"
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
    
    remark: Mapped[str] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        nullable=False,
        comment="流水创建时间（不可修改）"
    )
    
    member_account: Mapped["MemberAccount"] = relationship("MemberAccount", back_populates="ledgers")
    recharge_order: Mapped["RechargeOrder"] = relationship("RechargeOrder", backref="ledgers")
    consume_order: Mapped["ConsumeOrder"] = relationship("ConsumeOrder", backref="ledgers")
    
    def __repr__(self):
        return f"<AccountLedger(id={self.id}, type={self.ledger_type}, amount={self.amount})>"
