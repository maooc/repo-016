from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class RechargeOrderCreate(BaseModel):
    business_no: str = Field(..., min_length=1, max_length=64, description="充值业务单号，用于幂等")
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2, description="充值金额")
    store_id: Optional[str] = Field(None, max_length=32, description="门店ID")
    store_name: Optional[str] = Field(None, max_length=100, description="门店名称")
    remark: Optional[str] = Field(None, description="备注")
    
    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0"):
            raise ValueError("充值金额必须大于0")
        return v


class RechargeOrderResponse(BaseModel):
    id: int
    business_no: str
    order_no: str
    member_id: int
    store_id: Optional[str]
    store_name: Optional[str]
    amount: Decimal = Field(..., decimal_places=2)
    status: str
    payment_channel: Optional[str]
    payment_no: Optional[str]
    paid_at: Optional[datetime]
    remark: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class PaymentCallback(BaseModel):
    order_no: str = Field(..., description="系统充值订单号")
    business_no: str = Field(..., description="充值业务单号")
    payment_no: str = Field(default="MOCK_PAY_001", description="第三方支付流水号")
    payment_channel: str = Field(default="mock", description="支付渠道")
    amount: Decimal = Field(..., gt=0, description="支付金额")
    success: bool = Field(default=True, description="是否支付成功")
