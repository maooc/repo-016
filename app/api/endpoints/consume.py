from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal

from app.database import get_async_session
from app.models.user import User
from app.schemas.consume_order import (
    ConsumeOrderCreate, 
    ConsumeOrderResponse,
    RefundRequest
)
from app.api.deps import get_current_active_user
from app.services.account_service import AccountService
from app.config import ConsumeStatus, UserRole

router = APIRouter(prefix="/consumes", tags=["消费管理"])


@router.post("", response_model=ConsumeOrderResponse, summary="创建消费扣款")
async def create_consume(
    consume_data: ConsumeOrderCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    创建消费扣款（幂等）
    
    门店POS发起消费扣款。使用 business_no 实现幂等，重复请求返回原结果。
    
    核心逻辑：
    1. 幂等检查：如果 business_no 已存在，直接返回原订单
    2. 余额检查：余额不得小于消费金额
    3. 事务内：创建订单 + 更新余额 + 写入流水
    
    - **business_no**: 消费业务单号，用于幂等（POS传入）
    - **phone/member_no**: 会员手机号或卡号（至少传一个）
    - **amount**: 消费金额
    - **store_id/store_name**: 门店信息
    """
    existing_order = await AccountService.get_consume_order_by_business_no(
        session, consume_data.business_no
    )
    
    if existing_order:
        return ConsumeOrderResponse.model_validate(existing_order)
    
    member_account = None
    
    if consume_data.phone:
        member_account = await AccountService.get_member_account_by_phone(
            session, consume_data.phone
        )
    elif consume_data.member_no:
        member_account = await AccountService.get_member_account_by_member_no(
            session, consume_data.member_no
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
    
    if member_account.balance < consume_data.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"余额不足: 当前余额 {member_account.balance} 元，需要 {consume_data.amount} 元"
        )
    
    try:
        order, ledger = await AccountService.create_consume_order(
            session=session,
            member_id=member_account.user_id,
            business_no=consume_data.business_no,
            amount=consume_data.amount,
            store_id=consume_data.store_id,
            store_name=consume_data.store_name,
            goods_name=consume_data.goods_name,
            pos_no=consume_data.pos_no,
            remark=consume_data.remark
        )
        await session.commit()
        await session.refresh(order)
        
        return ConsumeOrderResponse.model_validate(order)
    except ValueError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{order_no}", response_model=ConsumeOrderResponse, summary="消费详情")
async def get_consume_order(
    order_no: str,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    查询消费订单详情
    """
    order = await AccountService.get_consume_order_by_order_no(session, order_no)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="消费订单不存在"
        )
    
    if order.member_id != current_user.id and current_user.role not in [UserRole.STAFF, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此订单"
        )
    
    return ConsumeOrderResponse.model_validate(order)


@router.post("/refund", response_model=ConsumeOrderResponse, summary="发起退款")
async def create_refund(
    refund_data: RefundRequest,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    发起退款冲正（幂等）
    
    对已消费的订单发起退款，余额将恢复到会员账户。
    使用 refund_business_no 实现幂等，重复请求返回原结果。
    
    核心逻辑：
    1. 幂等检查：如果 refund_business_no 已存在，返回原结果
    2. 订单状态检查：必须是 paid 状态
    3. 退款金额检查：不得大于原消费金额
    4. 事务内：更新订单状态 + 恢复余额 + 写入退款流水
    
    - **consume_order_no**: 原消费订单号
    - **business_no**: 退款业务单号，用于幂等
    - **refund_amount**: 退款金额（不传则全额退款）
    """
    consume_order = await AccountService.get_consume_order_by_order_no(
        session, refund_data.consume_order_no
    )
    
    if not consume_order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="消费订单不存在"
        )
    
    if consume_order.status == ConsumeStatus.REFUNDED:
        return ConsumeOrderResponse.model_validate(consume_order)
    
    if consume_order.status != ConsumeStatus.PAID:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"订单状态不允许退款: {consume_order.status}"
        )
    
    refund_amount = refund_data.refund_amount
    if refund_amount is None:
        refund_amount = consume_order.amount
    
    if refund_amount > consume_order.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"退款金额不能大于消费金额: {refund_amount} > {consume_order.amount}"
        )
    
    try:
        order, ledger = await AccountService.process_refund(
            session=session,
            consume_order=consume_order,
            refund_business_no=refund_data.business_no,
            refund_amount=refund_amount,
            remark=refund_data.remark
        )
        await session.commit()
        await session.refresh(order)
        
        return ConsumeOrderResponse.model_validate(order)
    except ValueError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
