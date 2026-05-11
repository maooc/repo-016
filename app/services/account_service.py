from datetime import datetime
from decimal import Decimal
from typing import Optional, Tuple, List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, func, or_
from sqlalchemy.orm import selectinload

from app.models.user import User
from app.models.member_account import MemberAccount
from app.models.recharge_order import RechargeOrder
from app.models.consume_order import ConsumeOrder
from app.models.account_ledger import AccountLedger
from app.config import RechargeStatus, ConsumeStatus, LedgerType, settings
from app.services.utils import generate_recharge_order_no, generate_consume_order_no


class AccountService:
    @staticmethod
    async def get_member_account_by_user_id(
        session: AsyncSession,
        user_id: int
    ) -> Optional[MemberAccount]:
        result = await session.execute(
            select(MemberAccount).where(MemberAccount.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_member_account_by_member_no(
        session: AsyncSession,
        member_no: str
    ) -> Optional[MemberAccount]:
        result = await session.execute(
            select(MemberAccount)
            .options(selectinload(MemberAccount.user))
            .where(MemberAccount.member_no == member_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_member_account_by_phone(
        session: AsyncSession,
        phone: str
    ) -> Optional[MemberAccount]:
        result = await session.execute(
            select(MemberAccount)
            .options(selectinload(MemberAccount.user))
            .join(User)
            .where(User.phone == phone)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_balance(
        session: AsyncSession,
        member_account: MemberAccount
    ) -> dict:
        await session.refresh(member_account)
        user = member_account.user
        return {
            "member_no": member_account.member_no,
            "username": user.username if user else None,
            "phone": user.phone if user else "",
            "balance": member_account.balance,
            "total_recharge": member_account.total_recharge,
            "total_consume": member_account.total_consume
        }
    
    @staticmethod
    async def create_recharge_order(
        session: AsyncSession,
        member_id: int,
        business_no: str,
        amount: Decimal,
        store_id: Optional[str] = None,
        store_name: Optional[str] = None,
        remark: Optional[str] = None
    ) -> RechargeOrder:
        """创建充值订单（幂等）
        
        注意：此方法不提交事务，需要调用者在外部处理事务
        """
        existing = await AccountService.get_recharge_order_by_business_no(
            session, business_no
        )
        if existing:
            return existing
        
        order = RechargeOrder(
            business_no=business_no,
            order_no=generate_recharge_order_no(),
            member_id=member_id,
            store_id=store_id or settings.STORE_ID,
            store_name=store_name or settings.STORE_NAME,
            amount=amount,
            status=RechargeStatus.PENDING,
            remark=remark
        )
        session.add(order)
        await session.flush()
        return order
    
    @staticmethod
    async def get_recharge_order_by_business_no(
        session: AsyncSession,
        business_no: str
    ) -> Optional[RechargeOrder]:
        result = await session.execute(
            select(RechargeOrder).where(RechargeOrder.business_no == business_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_recharge_order_by_order_no(
        session: AsyncSession,
        order_no: str
    ) -> Optional[RechargeOrder]:
        result = await session.execute(
            select(RechargeOrder).where(RechargeOrder.order_no == order_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def process_recharge_payment_success(
        session: AsyncSession,
        recharge_order: RechargeOrder,
        payment_no: str,
        payment_channel: str
    ) -> Tuple[RechargeOrder, AccountLedger]:
        """处理充值支付成功
        
        核心逻辑：
        1. 更新充值订单状态为 paid
        2. 更新会员账户余额和累计充值
        3. 写入账户流水（不可变）
        
        整个过程在事务内完成
        """
        if recharge_order.status == RechargeStatus.PAID:
            ledger_result = await session.execute(
                select(AccountLedger).where(
                    AccountLedger.recharge_order_id == recharge_order.id
                )
            )
            ledger = ledger_result.scalar_one_or_none()
            return recharge_order, ledger
        
        member_account = await AccountService.get_member_account_by_user_id(
            session, recharge_order.member_id
        )
        if not member_account:
            raise ValueError("会员账户不存在")
        
        balance_before = member_account.balance
        amount = recharge_order.amount
        balance_after = balance_before + amount
        
        ledger = AccountLedger(
            member_account_id=member_account.id,
            business_no=recharge_order.business_no,
            ledger_type=LedgerType.RECHARGE,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            recharge_order_id=recharge_order.id,
            store_id=recharge_order.store_id,
            store_name=recharge_order.store_name,
            remark=f"充值入账: {amount}元"
        )
        
        member_account.balance = balance_after
        member_account.total_recharge = member_account.total_recharge + amount
        
        recharge_order.status = RechargeStatus.PAID
        recharge_order.payment_no = payment_no
        recharge_order.payment_channel = payment_channel
        recharge_order.paid_at = datetime.utcnow()
        
        session.add(ledger)
        await session.flush()
        
        return recharge_order, ledger
    
    @staticmethod
    async def create_consume_order(
        session: AsyncSession,
        member_id: int,
        business_no: str,
        amount: Decimal,
        store_id: str,
        store_name: str,
        goods_name: Optional[str] = None,
        pos_no: Optional[str] = None,
        remark: Optional[str] = None
    ) -> Tuple[ConsumeOrder, AccountLedger]:
        """创建消费订单（幂等扣款）
        
        核心逻辑：
        1. 检查幂等：如果 business_no 已存在，直接返回原订单
        2. 检查余额：余额不得小于消费金额
        3. 在事务内：
           - 创建消费订单
           - 更新会员账户余额和累计消费
           - 写入账户流水（不可变）
        """
        existing = await AccountService.get_consume_order_by_business_no(
            session, business_no
        )
        if existing:
            ledger_result = await session.execute(
                select(AccountLedger).where(
                    AccountLedger.related_order_id == existing.id,
                    AccountLedger.related_order_type == "consume_order",
                    AccountLedger.ledger_type == LedgerType.CONSUME
                )
            )
            ledger = ledger_result.scalar_one_or_none()
            return existing, ledger
        
        member_account = await AccountService.get_member_account_by_user_id(
            session, member_id
        )
        if not member_account:
            raise ValueError("会员账户不存在")
        
        if member_account.balance < amount:
            raise ValueError(f"余额不足: 当前余额 {member_account.balance} 元，需要 {amount} 元")
        
        balance_before = member_account.balance
        amount_negative = -amount
        balance_after = balance_before + amount_negative
        
        order = ConsumeOrder(
            business_no=business_no,
            order_no=generate_consume_order_no(),
            member_id=member_id,
            store_id=store_id,
            store_name=store_name,
            amount=amount,
            status=ConsumeStatus.PAID,
            goods_name=goods_name,
            pos_no=pos_no,
            remark=remark
        )
        session.add(order)
        await session.flush()
        
        ledger = AccountLedger(
            member_account_id=member_account.id,
            business_no=f"CONSUME_{business_no}",
            ledger_type=LedgerType.CONSUME,
            amount=amount_negative,
            balance_before=balance_before,
            balance_after=balance_after,
            consume_order_id=order.id,
            store_id=store_id,
            store_name=store_name,
            remark=f"消费扣款: {amount}元"
        )
        
        member_account.balance = balance_after
        member_account.total_consume = member_account.total_consume + amount
        
        session.add(ledger)
        await session.flush()
        
        return order, ledger
    
    @staticmethod
    async def get_consume_order_by_business_no(
        session: AsyncSession,
        business_no: str
    ) -> Optional[ConsumeOrder]:
        result = await session.execute(
            select(ConsumeOrder).where(ConsumeOrder.business_no == business_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_consume_order_by_order_no(
        session: AsyncSession,
        order_no: str
    ) -> Optional[ConsumeOrder]:
        result = await session.execute(
            select(ConsumeOrder).where(ConsumeOrder.order_no == order_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def process_refund(
        session: AsyncSession,
        consume_order: ConsumeOrder,
        refund_business_no: str,
        refund_amount: Optional[Decimal] = None,
        remark: Optional[str] = None
    ) -> Tuple[ConsumeOrder, AccountLedger]:
        """处理退款冲正
        
        核心逻辑：
        1. 检查幂等：如果 refund_business_no 已存在，返回原退款记录
        2. 检查订单状态：必须是 paid 状态
        3. 检查退款金额：不得大于原消费金额
        4. 在事务内：
           - 更新消费订单状态为 refunded
           - 更新会员账户余额
           - 写入账户流水（退款流水，不可变）
        """
        existing_ledger = await AccountService.get_ledger_by_business_no(
            session, f"REFUND_{refund_business_no}"
        )
        if existing_ledger:
            return consume_order, existing_ledger
        
        if consume_order.status == ConsumeStatus.REFUNDED:
            ledger_result = await session.execute(
                select(AccountLedger).where(
                    AccountLedger.consume_order_id == consume_order.id,
                    AccountLedger.ledger_type == LedgerType.REFUND
                )
            )
            ledger = ledger_result.scalar_one_or_none()
            return consume_order, ledger
        
        if refund_amount is None:
            refund_amount = consume_order.amount
        
        if refund_amount > consume_order.amount:
            raise ValueError(f"退款金额不能大于消费金额: {refund_amount} > {consume_order.amount}")
        
        member_account = await AccountService.get_member_account_by_user_id(
            session, consume_order.member_id
        )
        if not member_account:
            raise ValueError("会员账户不存在")
        
        balance_before = member_account.balance
        balance_after = balance_before + refund_amount
        
        ledger = AccountLedger(
            member_account_id=member_account.id,
            business_no=f"REFUND_{refund_business_no}",
            ledger_type=LedgerType.REFUND,
            amount=refund_amount,
            balance_before=balance_before,
            balance_after=balance_after,
            consume_order_id=consume_order.id,
            store_id=consume_order.store_id,
            store_name=consume_order.store_name,
            remark=f"退款冲正: {refund_amount}元, 原消费: {consume_order.order_no}"
        )
        
        member_account.balance = balance_after
        member_account.total_consume = member_account.total_consume - refund_amount
        
        consume_order.status = ConsumeStatus.REFUNDED
        consume_order.refund_amount = refund_amount
        consume_order.refund_at = datetime.utcnow()
        consume_order.refund_remark = remark or "退款冲正"
        
        session.add(ledger)
        await session.flush()
        
        return consume_order, ledger
    
    @staticmethod
    async def get_ledger_by_business_no(
        session: AsyncSession,
        business_no: str
    ) -> Optional[AccountLedger]:
        result = await session.execute(
            select(AccountLedger).where(AccountLedger.business_no == business_no)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_ledgers(
        session: AsyncSession,
        member_account_id: int,
        page: int = 1,
        page_size: int = 20,
        ledger_type: Optional[str] = None
    ) -> Tuple[List[AccountLedger], int]:
        query = select(AccountLedger).where(
            AccountLedger.member_account_id == member_account_id
        )
        
        if ledger_type:
            query = query.where(AccountLedger.ledger_type == ledger_type)
        
        count_query = select(func.count()).select_from(query.subquery())
        count_result = await session.execute(count_query)
        total = count_result.scalar_one()
        
        query = query.order_by(AccountLedger.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        
        result = await session.execute(query)
        ledgers = result.scalars().all()
        
        return list(ledgers), total
