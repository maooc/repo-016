from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ConsumeOrderCreate(BaseModel):
    business_no: str = Field(..., min_length=1, max_length=64, description="消费业务单号，用于幂等（POS传入）")
    member_no: Optional[str] = Field(None, max_length=32, description="会员卡号")
    phone: Optional[str] = Field(None, max_length=20, description="会员手机号（优先于 member_no）")
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2, description="消费金额")
    store_id: str = Field(..., min_length=1, max_length=32, description="门店ID")
    store_name: str = Field(..., min_length=1, max_length=100, description="门店名称")
    goods_name: Optional[str] = Field(None, max_length=255, description="商品名称/消费描述")
    pos_no: Optional[str] = Field(None, max_length=32, description="POS机编号")
    remark: Optional[str] = Field(None, description="备注")
    
    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0"):
            raise ValueError("消费金额必须大于0")
        return v


class ConsumeOrderResponse(BaseModel):
    id: int
    business_no: str
    order_no: str
    member_id: int
    store_id: str
    store_name: str
    amount: Decimal = Field(..., decimal_places=2)
    status: str
    goods_name: Optional[str]
    pos_no: Optional[str]
    refund_amount: Decimal = Field(..., decimal_places=2)
    refund_at: Optional[datetime]
    refund_remark: Optional[str]
    remark: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class RefundRequest(BaseModel):
    consume_order_no: str = Field(..., description="消费订单号")
    business_no: str = Field(..., min_length=1, max_length=64, description="退款业务单号，用于幂等")
    refund_amount: Optional[Decimal] = Field(None, gt=0, decimal_places=2, description="退款金额（不传则全额退款）")
    remark: Optional[str] = Field(None, description="退款备注")
