from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field


class MemberAccountResponse(BaseModel):
    id: int
    user_id: int
    member_no: str
    balance: Decimal = Field(..., decimal_places=2)
    total_recharge: Decimal = Field(..., decimal_places=2)
    total_consume: Decimal = Field(..., decimal_places=2)
    created_at: datetime
    updated_at: datetime
    
    username: Optional[str] = None
    phone: Optional[str] = None
    name: Optional[str] = None
    
    class Config:
        from_attributes = True
