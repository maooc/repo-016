from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_async_session
from app.models.user import User
from app.schemas.ledger import LedgerResponse
from app.api.deps import get_current_active_user
from app.services.account_service import AccountService

router = APIRouter(prefix="/ledgers", tags=["流水管理"])


@router.get("", response_model=dict, summary="流水列表")
async def get_ledgers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    ledger_type: Optional[str] = Query(None, description="流水类型: recharge/consume/refund"),
    member_no: Optional[str] = Query(None, description="会员卡号（可选，管理员可查询）"),
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    查询账户流水列表
    
    - **page**: 页码，从1开始
    - **page_size**: 每页数量，最大100
    - **ledger_type**: 可选，按类型过滤：recharge(充值)/consume(消费)/refund(退款)
    - **member_no**: 可选，管理员可指定查询其他会员的流水
    """
    member_account = None
    
    if member_no:
        member_account = await AccountService.get_member_account_by_member_no(
            session, member_no
        )
        if not member_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会员账户不存在"
            )
    else:
        member_account = await AccountService.get_member_account_by_user_id(
            session, current_user.id
        )
        if not member_account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会员账户不存在"
            )
    
    ledgers, total = await AccountService.get_ledgers(
        session=session,
        member_account_id=member_account.id,
        page=page,
        page_size=page_size,
        ledger_type=ledger_type
    )
    
    ledger_responses = [
        LedgerResponse.model_validate(ledger) 
        for ledger in ledgers
    ]
    
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": ledger_responses
    }
