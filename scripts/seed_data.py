import asyncio
import sys
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, ".")

from app.models.user import User
from app.models.member_account import MemberAccount
from app.core.security import get_password_hash
from app.config import UserRole, settings
from app.services.utils import generate_member_no


async def seed_data():
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
    )
    async_session_maker = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session_maker() as session:
        print("开始初始化种子数据...")
        
        admin = User(
            username="admin",
            password_hash=get_password_hash("admin123"),
            role=UserRole.ADMIN,
            phone="13800000000",
            name="系统管理员"
        )
        session.add(admin)
        
        staff = User(
            username="staff",
            password_hash=get_password_hash("staff123"),
            role=UserRole.STAFF,
            phone="13800000001",
            name="店员小张"
        )
        session.add(staff)
        
        member1 = User(
            username="member1",
            password_hash=get_password_hash("member123"),
            role=UserRole.MEMBER,
            phone="13900000001",
            name="会员李小明"
        )
        session.add(member1)
        
        member2 = User(
            username="member2",
            password_hash=get_password_hash("member123"),
            role=UserRole.MEMBER,
            phone="13900000002",
            name="会员王小红"
        )
        session.add(member2)
        
        await session.flush()
        
        account1 = MemberAccount(
            user_id=member1.id,
            member_no=generate_member_no(),
            balance=Decimal("0.00"),
            total_recharge=Decimal("0.00"),
            total_consume=Decimal("0.00")
        )
        session.add(account1)
        
        account2 = MemberAccount(
            user_id=member2.id,
            member_no=generate_member_no(),
            balance=Decimal("0.00"),
            total_recharge=Decimal("0.00"),
            total_consume=Decimal("0.00")
        )
        session.add(account2)
        
        staff_account = MemberAccount(
            user_id=staff.id,
            member_no=generate_member_no(),
            balance=Decimal("0.00"),
            total_recharge=Decimal("0.00"),
            total_consume=Decimal("0.00")
        )
        session.add(staff_account)
        
        admin_account = MemberAccount(
            user_id=admin.id,
            member_no=generate_member_no(),
            balance=Decimal("0.00"),
            total_recharge=Decimal("0.00"),
            total_consume=Decimal("0.00")
        )
        session.add(admin_account)
        
        await session.commit()
        
        print("\n初始化完成！以下是创建的账号：")
        print("=" * 60)
        print(f"管理员账号:")
        print(f"  用户名: admin, 密码: admin123")
        print(f"  手机号: 13800000000")
        print()
        print(f"店员账号:")
        print(f"  用户名: staff, 密码: staff123")
        print(f"  手机号: 13800000001")
        print()
        print(f"会员账号 1:")
        print(f"  用户名: member1, 密码: member123")
        print(f"  手机号: 13900000001, 姓名: 会员李小明")
        print(f"  会员卡号: {account1.member_no}")
        print()
        print(f"会员账号 2:")
        print(f"  用户名: member2, 密码: member123")
        print(f"  手机号: 13900000002, 姓名: 会员王小红")
        print(f"  会员卡号: {account2.member_no}")
        print("=" * 60)
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_data())
