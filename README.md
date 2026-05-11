# 会员储值卡与消费流水系统 (MVP)

高端连锁门店会员充值消费业务系统 MVP 版本。

## 技术栈

- **Python 3.11** - 运行于 postgres:15-bookworm 基础镜像
- **FastAPI 0.115** - Web 框架
- **SQLAlchemy 2.x** - ORM
- **Alembic** - 数据库迁移
- **PostgreSQL 15** - 关系型数据库（镜像内嵌）
- **Redis** - 缓存/幂等控制（镜像内嵌）
- **JWT** - 认证
- **Dockerfile** - 单容器启动

## 核心特性

### 资金闭环（10个 API）
1. **登录** - JWT 认证
2. **会员账户详情** - 查询会员信息
3. **创建充值** - 生成充值订单
4. **Mock 支付成功回调** - 模拟支付渠道回调入账
5. **创建消费扣款** - 门店 POS 消费扣款
6. **消费详情** - 查询消费订单
7. **发起退款** - 消费退款冲正
8. **流水列表** - 账户流水查询
9. **余额查询** - 查询当前余额
10. **健康检查** - 服务健康状态

### 企业级特征
1. **资金流水不可变**
   - 所有余额变更必须在事务内写入 `account_ledgers`
   - 历史流水不可修改，只可追加

2. **幂等扣款**
   - 充值、扣款、退款都使用 `business_no` 幂等
   - 重复请求返回原结果，不重复操作

3. **余额保护**
   - 消费不得把余额扣成负数
   - 数据库层面有余额检查

### 状态收敛
- **充值订单**: `pending` / `paid`
- **消费订单**: `paid` / `refunded`
- **流水类型**: `recharge` / `consume` / `refund`

### 数据表（5张）
1. `users` - 用户表（会员/店员/管理员）
2. `member_accounts` - 会员账户表
3. `recharge_orders` - 充值订单表
4. `consume_orders` - 消费订单表
5. `account_ledgers` - 账户流水表（不可变）

## 快速开始

### Dockerfile 单容器启动

```bash
# 构建镜像
docker build -t member-stored-value-ledger-system .

# 启动服务（宿主机端口 18016）
docker run -d -p 18016:8000 --name docker-question-016 member-stored-value-ledger-system
```

镜像内已经安装 PostgreSQL 15 和 Redis。容器启动时会自动创建数据库、执行 Alembic 迁移、初始化种子数据，然后启动 FastAPI 服务，不需要额外启动数据库或 Redis 容器。

### 访问服务

- API 文档: http://127.0.0.1:18016/docs
- OpenAPI JSON: http://127.0.0.1:18016/openapi.json
- 健康检查: http://127.0.0.1:18016/api/v1/health

## 预设账号

容器启动后自动创建以下账号：

| 角色 | 用户名 | 密码 | 手机号 | 备注 |
|------|--------|------|--------|------|
| 管理员 | admin | admin123 | 13800000000 | 系统管理员 |
| 店员 | staff | staff123 | 13800000001 | 店员小张 |
| 会员 | member1 | member123 | 13900000001 | 会员李小明 |
| 会员 | member2 | member123 | 13900000002 | 会员王小红 |

## API 调用示例 (curl)

### 1. 登录获取 Token

```bash
# 会员登录
curl -X POST http://127.0.0.1:18016/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"member1","password":"member123"}'

# 店员登录
curl -X POST http://127.0.0.1:18016/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"staff","password":"staff123"}'
```

返回示例：
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**将 Token 保存到环境变量：**
```bash
export TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### 2. 查询会员账户详情

```bash
curl -X GET http://127.0.0.1:18016/api/v1/members/me \
  -H "Authorization: Bearer $TOKEN"
```

### 3. 余额查询

```bash
# 查询当前登录用户余额
curl -X GET http://127.0.0.1:18016/api/v1/members/balance \
  -H "Authorization: Bearer $TOKEN"

# 通过手机号查询（店员/管理员）
curl -X GET "http://127.0.0.1:18016/api/v1/members/balance?phone=13900000001" \
  -H "Authorization: Bearer $TOKEN"
```

### 4. 创建充值订单

```bash
curl -X POST http://127.0.0.1:18016/api/v1/recharges \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "business_no": "RC202401010001",
    "amount": 1000.00,
    "store_id": "STORE_001",
    "store_name": "朝阳旗舰店",
    "remark": "会员充值"
  }'
```

**注意**: `business_no` 用于幂等，重复请求返回原订单。

### 5. Mock 支付成功回调（入账）

```bash
# 使用上一步返回的 order_no
export ORDER_NO="RC1704061234567890"

curl -X POST http://127.0.0.1:18016/api/v1/recharges/callback \
  -H "Content-Type: application/json" \
  -d "{
    \"order_no\": \"$ORDER_NO\",
    \"business_no\": \"RC202401010001\",
    \"payment_no\": \"MOCK_PAY_202401010001\",
    \"payment_channel\": \"mock_wechat\",
    \"amount\": 1000.00,
    \"success\": true
  }"
```

此时会员余额应增加 1000.00 元。

### 6. 查询余额（确认充值到账）

```bash
curl -X GET http://127.0.0.1:18016/api/v1/members/balance \
  -H "Authorization: Bearer $TOKEN"
```

### 7. 创建消费扣款

```bash
# 使用店员登录
export STAFF_TOKEN="..."

curl -X POST http://127.0.0.1:18016/api/v1/consumes \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $STAFF_TOKEN" \
  -d '{
    "business_no": "CS202401010001",
    "phone": "13900000001",
    "amount": 200.00,
    "store_id": "STORE_001",
    "store_name": "朝阳旗舰店",
    "goods_name": "精选商品套餐",
    "pos_no": "POS_001"
  }'
```

### 8. 查询消费详情

```bash
export CONSUME_ORDER_NO="CS1704061234567890"

curl -X GET http://127.0.0.1:18016/api/v1/consumes/$CONSUME_ORDER_NO \
  -H "Authorization: Bearer $TOKEN"
```

### 9. 发起退款冲正

```bash
curl -X POST http://127.0.0.1:18016/api/v1/consumes/refund \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $STAFF_TOKEN" \
  -d "{
    \"consume_order_no\": \"$CONSUME_ORDER_NO\",
    \"business_no\": \"RF202401010001\",
    \"refund_amount\": 200.00,
    \"remark\": \"商品退货退款\"
  }"
```

### 10. 查询账户流水

```bash
# 查询所有流水
curl -X GET "http://127.0.0.1:18016/api/v1/ledgers?page=1&page_size=20" \
  -H "Authorization: Bearer $TOKEN"

# 按类型过滤（recharge/consume/refund）
curl -X GET "http://127.0.0.1:18016/api/v1/ledgers?ledger_type=recharge" \
  -H "Authorization: Bearer $TOKEN"
```

### 11. 健康检查

```bash
curl -X GET http://127.0.0.1:18016/api/v1/health
```

## 验证命令

```bash
# 构建镜像
docker build -t member-stored-value-ledger-system .

# 运行容器
docker run -d -p 18016:8000 --name docker-question-016 member-stored-value-ledger-system

# 健康检查
curl -fsS http://127.0.0.1:18016/api/v1/health

# Git baseline 验证
docker exec docker-question-016 git status --short

# 清理
docker rm -f docker-question-016
```

## 项目结构

```
016_member-stored-value-ledger-system/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置
│   ├── database.py             # 数据库连接
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py             # 依赖注入（认证等）
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       ├── auth.py         # 登录 API
│   │       ├── member.py       # 会员账户、余额查询
│   │       ├── recharge.py     # 充值、支付回调
│   │       ├── consume.py      # 消费扣款、退款
│   │       ├── ledger.py       # 流水查询
│   │       └── health.py       # 健康检查
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py             # users 表
│   │   ├── member_account.py   # member_accounts 表
│   │   ├── recharge_order.py   # recharge_orders 表
│   │   ├── consume_order.py    # consume_orders 表
│   │   └── account_ledger.py   # account_ledgers 表
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── member_account.py
│   │   ├── recharge_order.py
│   │   ├── consume_order.py
│   │   └── ledger.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py     # 认证服务
│   │   ├── account_service.py  # 账户核心业务
│   │   └── utils.py            # 工具函数
│   └── core/
│       ├── __init__.py
│       ├── security.py         # JWT、密码哈希
│       └── idempotency.py      # 幂等控制
├── alembic/
│   ├── __init__.py
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── __init__.py
│       └── 001_initial_tables.py
├── scripts/
│   ├── __init__.py
│   └── seed_data.py            # 种子数据
├── alembic.ini
├── Dockerfile
├── start.sh                    # 容器启动脚本
├── requirements.txt
└── README.md
```

## 注意事项

1. **金额全部使用 Decimal**: 所有涉及金额的字段都使用 Python 的 `Decimal` 类型，避免浮点数精度问题。

2. **资金流水不可变**: `account_ledgers` 表只允许 INSERT，不允许 UPDATE 或 DELETE。代码层面也不提供修改接口。

3. **幂等控制**: 所有涉及资金变更的接口（充值、消费、退款）都必须传入 `business_no`，系统使用该字段进行幂等控制。

4. **数据库唯一约束**: 关键业务字段（business_no, order_no, member_no 等）都有数据库层面的唯一约束，确保数据一致性。

5. **事务处理**: 所有余额变更操作都在数据库事务内执行，确保原子性。
