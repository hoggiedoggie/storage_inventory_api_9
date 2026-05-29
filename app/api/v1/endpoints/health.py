import os
from fastapi import APIRouter, Response, status
from motor.motor_asyncio import AsyncIOMotorClient
import redis.asyncio as aioredis
import aio_pika

router = APIRouter()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

if REDIS_PASSWORD:
    REDIS_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}"
else:
    REDIS_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}"

RABBITMQ_USER = os.getenv("RABBITMQ_USER", "student")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "secure_pass")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")  

RABBITMQ_URL = os.getenv("RABBITMQ_URL")
if not RABBITMQ_URL:
    RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}:5672/"


@router.get("/health/live", status_code=status.HTTP_200_OK)
async def liveness_probe():
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness_probe(response: Response):
    checks = {
        "mongodb": False,
        "redis": False,
        "rabbitmq": False
    }
    
    try:
        client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        await client.admin.command('ping')
        checks["mongodb"] = True
    except Exception:
        pass
    
    try:
        r = aioredis.from_url(REDIS_URL, socket_timeout=2)
        await r.ping()
        await r.close()
        checks["redis"] = True
    except Exception:
        pass

    try:
        connection = await aio_pika.connect_robust(RABBITMQ_URL, timeout=2)
        await connection.close()
        checks["rabbitmq"] = True
    except Exception:
        pass

    if not all(checks.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unhealthy", "details": checks}
        
    return {"status": "healthy", "details": checks}