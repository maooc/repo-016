from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import redis.asyncio as redis

from app.database import get_async_session
from app.config import settings

router = APIRouter(prefix="/health", tags=["健康检查"])


@router.get("", summary="健康检查")
async def health_check(
    session: AsyncSession = Depends(get_async_session)
):
    """
    服务健康检查接口
    
    检查数据库和 Redis 连接是否正常
    """
    status_info = {
        "status": "healthy",
        "version": "1.0.0",
        "services": {
            "api": "ok"
        }
    }
    
    try:
        result = await session.execute(text("SELECT 1"))
        result.scalar_one_or_none()
        status_info["services"]["database"] = "ok"
    except Exception as e:
        status_info["services"]["database"] = f"error: {str(e)}"
        status_info["status"] = "unhealthy"
    
    try:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        await redis_client.ping()
        await redis_client.close()
        status_info["services"]["redis"] = "ok"
    except Exception as e:
        status_info["services"]["redis"] = f"error: {str(e)}"
        status_info["status"] = "unhealthy"
    
    return status_info
