from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import (
    auth,
    member,
    recharge,
    consume,
    ledger,
    health,
)
from app.core.idempotency import idempotency_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    await idempotency_service.init()
    yield
    await idempotency_service.close()


app = FastAPI(
    title="会员储值卡与消费流水系统",
    description="""
    高端连锁门店会员充值消费业务系统 MVP 版本
    
    ## 核心功能
    - 会员充值（支持 mock 支付回调）
    - 门店消费扣款（幂等，余额检查）
    - 退款冲正
    - 余额查询与流水查询
    
    ## 企业级特性
    1. **资金流水不可变**: 所有余额变更必须在事务内写入 account_ledgers，历史流水不可修改
    2. **幂等扣款**: 充值、扣款、退款都使用 business_no 实现幂等，重复请求返回原结果
    
    ## 状态定义
    - 充值订单: pending / paid
    - 消费订单: paid / refunded
    """,
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "认证", "description": "用户登录认证"},
        {"name": "会员账户", "description": "会员账户管理、余额查询"},
        {"name": "充值管理", "description": "充值订单创建、支付回调"},
        {"name": "消费管理", "description": "消费扣款、退款冲正"},
        {"name": "流水管理", "description": "账户流水查询"},
        {"name": "健康检查", "description": "服务健康状态检查"},
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(member.router, prefix="/api/v1")
app.include_router(recharge.router, prefix="/api/v1")
app.include_router(consume.router, prefix="/api/v1")
app.include_router(ledger.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
