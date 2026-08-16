"""
API Dependencies
Common dependencies used across API endpoints
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import structlog

from ..db.database import get_db
from ..db.session import get_redis, get_lance_db
from ..core.config import settings
from ..core.exceptions import DoclingException

logger = structlog.get_logger()

# Security
security = HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[dict]:
    """
    Get current user from JWT token (optional authentication)
    Returns None if no authentication is provided
    """
    if not credentials:
        return None
    
    try:
        # JWT token validation would go here
        # For now, return a mock user
        return {
            "id": "user_123",
            "email": "user@example.com",
            "roles": ["user"]
        }
    except Exception as e:
        logger.warning("Invalid authentication token", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def require_auth(
    current_user: Optional[dict] = Depends(get_current_user)
) -> dict:
    """Require authentication"""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user

async def get_db_session() -> AsyncSession:
    """Get database session dependency"""
    async for session in get_db():
        yield session

async def get_redis_client():
    """Get Redis client dependency"""
    return await get_redis()

async def get_vector_db():
    """Get vector database dependency"""
    return get_lance_db()

class CommonQueryParams:
    """Common query parameters for pagination"""
    
    def __init__(
        self,
        skip: int = 0,
        limit: int = 20,
        order_by: Optional[str] = None,
        order_desc: bool = False
    ):
        self.skip = max(0, skip)
        self.limit = min(100, max(1, limit))  # Cap at 100
        self.order_by = order_by
        self.order_desc = order_desc

def get_pagination_params(
    skip: int = 0,
    limit: int = 20,
    order_by: Optional[str] = None,
    order_desc: bool = False
) -> CommonQueryParams:
    """Get pagination parameters"""
    return CommonQueryParams(skip, limit, order_by, order_desc)
