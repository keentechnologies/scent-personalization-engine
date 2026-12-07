from app.core.redis import redis_client
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/redis-test")
def redis_test():
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis is not configured")

    redis_client.set("test", "working")
    value = redis_client.get("test")

    return {
        "redis": value
    }
