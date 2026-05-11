import json
from datetime import timedelta
from typing import Any, Optional
import redis.asyncio as redis
from app.config import settings


class IdempotencyService:
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.default_ttl = timedelta(hours=24)
    
    async def init(self):
        if self.redis_client is None:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
    
    async def close(self):
        if self.redis_client:
            await self.redis_client.close()
            self.redis_client = None
    
    async def get(self, key: str) -> Optional[dict]:
        if self.redis_client is None:
            await self.init()
        data = await self.redis_client.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[timedelta] = None
    ) -> bool:
        if self.redis_client is None:
            await self.init()
        if ttl is None:
            ttl = self.default_ttl
        try:
            await self.redis_client.setex(
                key,
                int(ttl.total_seconds()),
                json.dumps(value, default=str)
            )
            return True
        except Exception:
            return False
    
    async def try_acquire(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[timedelta] = None
    ) -> tuple[bool, Optional[dict]]:
        """
        尝试获取幂等锁。
        返回 (是否成功获取, 已存在的旧值)
        """
        if self.redis_client is None:
            await self.init()
        
        existing = await self.get(key)
        if existing is not None:
            return False, existing
        
        if ttl is None:
            ttl = self.default_ttl
        
        result = await self.redis_client.set(
            key,
            json.dumps(value, default=str),
            nx=True,
            ex=int(ttl.total_seconds())
        )
        
        if result:
            return True, None
        else:
            existing = await self.get(key)
            return False, existing


idempotency_service = IdempotencyService()


def generate_idempotency_key(prefix: str, business_no: str) -> str:
    return f"idempotency:{prefix}:{business_no}"
