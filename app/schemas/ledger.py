from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field


class LedgerResponse(BaseModel):
    id: int
    member_account_id: int
    business_no: str
    ledger_type: str
    amount: Decimal = Field(..., decimal_places=2)
    balance_before: Decimal = Field(..., decimal_places=2)
    balance_after: Decimal = Field(..., decimal_places=2)
    recharge_order_id: Optional[int]
    consume_order_id: Optional[int]
    store_id: Optional[str]
    store_name: Optional[str]
    remark: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class LedgerListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    data: List[LedgerResponse]


class BalanceResponse(BaseModel):
    member_no: str
    username: Optional[str]
    phone: str
    balance: Decimal = Field(..., decimal_places=2)
    total_recharge: Decimal = Field(..., decimal_places=2)
    total_consume: Decimal = Field(..., decimal_places=2)
