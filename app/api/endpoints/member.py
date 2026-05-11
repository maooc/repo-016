from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.models.user import User
from app.schemas.member_account import MemberAccountResponse
from app.schemas.ledger import BalanceResponse
from app.api.deps import get_current_active_user
from app.services.account_service import AccountService

router = APIRouter(prefix="/members", tags=["会员账户"])


@router.get("/me", response_model=MemberAccountResponse, summary="会员账户详情")
async def get_my_account(
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    获取当前登录用户的会员账户详情
    """
    account = await AccountService.get_member_account_by_user_id(
        session, current_user.id
    )
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会员账户不存在"
        )
    
    await session.refresh(account, ["user"])
    
    return MemberAccountResponse(
        id=account.id,
        user_id=account.user_id,
        member_no=account.member_no,
        balance=account.balance,
        total_recharge=account.total_recharge,
        total_consume=account.total_consume,
        created_at=account.created_at,
        updated_at=account.updated_at,
        username=current_user.username,
        phone=current_user.phone,
        name=current_user.name
    )


@router.get("/balance", response_model=BalanceResponse, summary="余额查询")
async def get_balance(
    member_no: str = None,
    phone: str = None,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    查询会员余额
    
    - **member_no**: 会员卡号（可选，优先使用）
    - **phone**: 手机号（可选，次选）
    - 如果都不传，则查询当前登录用户的余额
    """
    account = None
    
    if member_no:
        account = await AccountService.get_member_account_by_member_no(
            session, member_no
        )
    elif phone:
        account = await AccountService.get_member_account_by_phone(
            session, phone
        )
    else:
        account = await AccountService.get_member_account_by_user_id(
            session, current_user.id
        )
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会员账户不存在"
        )
    
    balance_info = await AccountService.get_balance(session, account)
    
    return BalanceResponse(**balance_info)
