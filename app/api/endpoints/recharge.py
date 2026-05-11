from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.database import get_async_session
from app.models.user import User
from app.schemas.recharge_order import (
    RechargeOrderCreate, 
    RechargeOrderResponse,
    PaymentCallback
)
from app.api.deps import get_current_active_user
from app.services.account_service import AccountService
from app.config import RechargeStatus

router = APIRouter(prefix="/recharges", tags=["充值管理"])


@router.post("", response_model=RechargeOrderResponse, summary="创建充值订单")
async def create_recharge(
    recharge_data: RechargeOrderCreate,
    current_user: User = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    """
    创建充值订单（幂等）
    
    - **business_no**: 充值业务单号，用于幂等，重复请求返回原订单
    - **amount**: 充值金额
    """
    existing_order = await AccountService.get_recharge_order_by_business_no(
        session, recharge_data.business_no
    )
    
    if existing_order:
        return RechargeOrderResponse.model_validate(existing_order)
    
    try:
        order = await AccountService.create_recharge_order(
            session=session,
            member_id=current_user.id,
            business_no=recharge_data.business_no,
            amount=recharge_data.amount,
            store_id=recharge_data.store_id,
            store_name=recharge_data.store_name,
            remark=recharge_data.remark
        )
        await session.commit()
        await session.refresh(order)
        
        return RechargeOrderResponse.model_validate(order)
    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/callback", response_model=RechargeOrderResponse, summary="Mock支付成功回调")
async def payment_callback(
    callback_data: PaymentCallback,
    session: AsyncSession = Depends(get_async_session)
):
    """
    Mock支付成功回调
    
    这个接口模拟支付渠道的回调，将充值订单标记为已支付并入账。
    实际生产环境中这个接口会被微信/支付宝等支付渠道调用。
    
    - **order_no**: 系统充值订单号
    - **business_no**: 充值业务单号
    - **payment_no**: 第三方支付流水号
    - **success**: 是否支付成功
    """
    order = await AccountService.get_recharge_order_by_order_no(
        session, callback_data.order_no
    )
    
    if not order:
        order = await AccountService.get_recharge_order_by_business_no(
            session, callback_data.business_no
        )
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="充值订单不存在"
        )
    
    if order.business_no != callback_data.business_no:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="业务单号不匹配"
        )
    
    if order.amount != callback_data.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="支付金额不匹配"
        )
    
    if not callback_data.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="支付失败"
        )
    
    if order.status == RechargeStatus.PAID:
        return RechargeOrderResponse.model_validate(order)
    
    try:
        order, ledger = await AccountService.process_recharge_payment_success(
            session=session,
            recharge_order=order,
            payment_no=callback_data.payment_no,
            payment_channel=callback_data.payment_channel
        )
        await session.commit()
        await session.refresh(order)
        
        return RechargeOrderResponse.model_validate(order)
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
