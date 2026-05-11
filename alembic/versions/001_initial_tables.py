"""initial tables

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('phone', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username', name='uq_users_username'),
        sa.UniqueConstraint('phone', name='uq_users_phone')
    )
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    op.create_index(op.f('ix_users_phone'), 'users', ['phone'], unique=True)
    
    op.create_table(
        'member_accounts',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('member_no', sa.String(length=32), nullable=False),
        sa.Column('balance', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('total_recharge', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('total_consume', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', name='uq_member_account_user_id'),
        sa.UniqueConstraint('member_no', name='uq_member_account_member_no')
    )
    op.create_index(op.f('ix_member_accounts_user_id'), 'member_accounts', ['user_id'], unique=True)
    op.create_index(op.f('ix_member_accounts_member_no'), 'member_accounts', ['member_no'], unique=True)
    
    op.create_table(
        'recharge_orders',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('business_no', sa.String(length=64), nullable=False),
        sa.Column('order_no', sa.String(length=32), nullable=False),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('store_id', sa.String(length=32), nullable=True),
        sa.Column('store_name', sa.String(length=100), nullable=True),
        sa.Column('amount', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('payment_channel', sa.String(length=32), nullable=True),
        sa.Column('payment_no', sa.String(length=64), nullable=True),
        sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_no', name='uq_recharge_order_business_no'),
        sa.UniqueConstraint('order_no', name='uq_recharge_order_order_no')
    )
    op.create_index(op.f('ix_recharge_orders_business_no'), 'recharge_orders', ['business_no'], unique=True)
    op.create_index(op.f('ix_recharge_orders_order_no'), 'recharge_orders', ['order_no'], unique=True)
    op.create_index(op.f('ix_recharge_orders_member_id'), 'recharge_orders', ['member_id'])
    op.create_index(op.f('ix_recharge_orders_status'), 'recharge_orders', ['status'])
    
    op.create_table(
        'consume_orders',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('business_no', sa.String(length=64), nullable=False),
        sa.Column('order_no', sa.String(length=32), nullable=False),
        sa.Column('member_id', sa.Integer(), nullable=False),
        sa.Column('store_id', sa.String(length=32), nullable=False),
        sa.Column('store_name', sa.String(length=100), nullable=False),
        sa.Column('amount', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('goods_name', sa.String(length=255), nullable=True),
        sa.Column('pos_no', sa.String(length=32), nullable=True),
        sa.Column('refund_amount', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('refund_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('refund_remark', sa.Text(), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['member_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_no', name='uq_consume_order_business_no'),
        sa.UniqueConstraint('order_no', name='uq_consume_order_order_no')
    )
    op.create_index(op.f('ix_consume_orders_business_no'), 'consume_orders', ['business_no'], unique=True)
    op.create_index(op.f('ix_consume_orders_order_no'), 'consume_orders', ['order_no'], unique=True)
    op.create_index(op.f('ix_consume_orders_member_id'), 'consume_orders', ['member_id'])
    op.create_index(op.f('ix_consume_orders_status'), 'consume_orders', ['status'])
    
    op.create_table(
        'account_ledgers',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('member_account_id', sa.Integer(), nullable=False),
        sa.Column('business_no', sa.String(length=64), nullable=False),
        sa.Column('ledger_type', sa.String(length=20), nullable=False),
        sa.Column('amount', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('balance_before', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('balance_after', sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column('recharge_order_id', sa.Integer(), nullable=True, comment='关联充值订单ID（充值流水用）'),
        sa.Column('consume_order_id', sa.Integer(), nullable=True, comment='关联消费订单ID（消费/退款流水用）'),
        sa.Column('store_id', sa.String(length=32), nullable=True),
        sa.Column('store_name', sa.String(length=100), nullable=True),
        sa.Column('remark', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['consume_order_id'], ['consume_orders.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['member_account_id'], ['member_accounts.id'], ),
        sa.ForeignKeyConstraint(['recharge_order_id'], ['recharge_orders.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_no', name='uq_account_ledger_business_no'),
        sa.CheckConstraint(
            "CASE WHEN ledger_type = 'recharge' THEN amount > 0 "
            "WHEN ledger_type = 'consume' THEN amount < 0 "
            "WHEN ledger_type = 'refund' THEN amount > 0 "
            "ELSE true END",
            name='ck_ledger_amount_direction'
        ),
        sa.CheckConstraint(
            "CASE WHEN ledger_type = 'recharge' THEN recharge_order_id IS NOT NULL AND consume_order_id IS NULL "
            "WHEN ledger_type = 'consume' THEN consume_order_id IS NOT NULL AND recharge_order_id IS NULL "
            "WHEN ledger_type = 'refund' THEN consume_order_id IS NOT NULL AND recharge_order_id IS NULL "
            "ELSE true END",
            name='ck_ledger_order_id_correctness'
        )
    )
    op.create_index(op.f('ix_account_ledgers_business_no'), 'account_ledgers', ['business_no'], unique=True)
    op.create_index(op.f('ix_account_ledgers_member_account_id'), 'account_ledgers', ['member_account_id'])
    op.create_index(op.f('ix_account_ledgers_ledger_type'), 'account_ledgers', ['ledger_type'])
    op.create_index(op.f('ix_account_ledgers_recharge_order_id'), 'account_ledgers', ['recharge_order_id'])
    op.create_index(op.f('ix_account_ledgers_consume_order_id'), 'account_ledgers', ['consume_order_id'])


def downgrade():
    op.drop_index(op.f('ix_account_ledgers_consume_order_id'), table_name='account_ledgers')
    op.drop_index(op.f('ix_account_ledgers_recharge_order_id'), table_name='account_ledgers')
    op.drop_index(op.f('ix_account_ledgers_ledger_type'), table_name='account_ledgers')
    op.drop_index(op.f('ix_account_ledgers_member_account_id'), table_name='account_ledgers')
    op.drop_index(op.f('ix_account_ledgers_business_no'), table_name='account_ledgers')
    op.drop_table('account_ledgers')
    
    op.drop_index(op.f('ix_consume_orders_status'), table_name='consume_orders')
    op.drop_index(op.f('ix_consume_orders_member_id'), table_name='consume_orders')
    op.drop_index(op.f('ix_consume_orders_order_no'), table_name='consume_orders')
    op.drop_index(op.f('ix_consume_orders_business_no'), table_name='consume_orders')
    op.drop_table('consume_orders')
    
    op.drop_index(op.f('ix_recharge_orders_status'), table_name='recharge_orders')
    op.drop_index(op.f('ix_recharge_orders_member_id'), table_name='recharge_orders')
    op.drop_index(op.f('ix_recharge_orders_order_no'), table_name='recharge_orders')
    op.drop_index(op.f('ix_recharge_orders_business_no'), table_name='recharge_orders')
    op.drop_table('recharge_orders')
    
    op.drop_index(op.f('ix_member_accounts_member_no'), table_name='member_accounts')
    op.drop_index(op.f('ix_member_accounts_user_id'), table_name='member_accounts')
    op.drop_table('member_accounts')
    
    op.drop_index(op.f('ix_users_phone'), table_name='users')
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_table('users')
