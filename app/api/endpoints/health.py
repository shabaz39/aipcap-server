from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import structlog
from datetime import datetime

from ...db.database import get_db
from ...db.session import get_redis, get_lance_db
from ...core.config import settings

router = APIRouter()
logger = structlog.get_logger()

@router.get("/")
async def health_check():
    """Basic health check"""
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.API_VERSION,
        "environment": settings.ENV
    }

@router.get("/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check including database connectivity"""
    
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }
    
    # Check PostgreSQL
    try:
        await db.execute(text("SELECT 1"))
        health_status["services"]["postgresql"] = {"status": "healthy"}
    except Exception as e:
        health_status["services"]["postgresql"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check Redis
    try:
        redis_client = await get_redis()
        await redis_client.ping()
        health_status["services"]["redis"] = {"status": "healthy"}
    except Exception as e:
        health_status["services"]["redis"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check LanceDB
    try:
        lance_db, lance_table = get_lance_db()
        if lance_db and lance_table:
            health_status["services"]["lancedb"] = {"status": "healthy"}
        else:
            health_status["services"]["lancedb"] = {"status": "unhealthy", "error": "Not connected"}
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["lancedb"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    return health_status