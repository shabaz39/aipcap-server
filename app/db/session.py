import redis.asyncio as redis
import lancedb
from typing import AsyncGenerator
import structlog
from ..core.config import settings

logger = structlog.get_logger()

# Redis connection
redis_client: redis.Redis = None

async def get_redis() -> redis.Redis:
    """Get Redis client"""
    global redis_client
    if redis_client is None:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20
        )
    return redis_client

async def close_redis():
    """Close Redis connection"""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None
        logger.info("Redis connection closed")

# LanceDB connection
lance_db = None
lance_table = None

def get_lance_db():
    """Get LanceDB connection"""
    global lance_db, lance_table
    if lance_db is None:
        lance_db = lancedb.connect(settings.LANCEDB_PATH)
        
        # Create table if it doesn't exist
        try:
            lance_table = lance_db.open_table(settings.LANCEDB_TABLE_NAME)
        except Exception:
            # Create new table with schema
            import pyarrow as pa
            schema = pa.schema([
                pa.field("id", pa.string()),
                pa.field("document_id", pa.string()),
                pa.field("element_id", pa.string()),
                pa.field("content", pa.string()),
                pa.field("element_type", pa.string()),
                pa.field("page_number", pa.int32()),
                pa.field("vector", pa.list_(pa.float32(), 1536)),  # OpenAI embedding size
                pa.field("metadata", pa.string()),
                pa.field("created_at", pa.timestamp('ms'))
            ])
            
            # Create empty table
            import pandas as pd
            empty_df = pd.DataFrame({
                "id": [],
                "document_id": [],
                "element_id": [],
                "content": [],
                "element_type": [],
                "page_number": [],
                "vector": [],
                "metadata": [],
                "created_at": []
            })
            
            lance_table = lance_db.create_table(
                settings.LANCEDB_TABLE_NAME,
                empty_df,
                schema=schema
            )
    
    return lance_db, lance_table

def close_lance_db():
    """Close LanceDB connection"""
    global lance_db, lance_table
    lance_db = None
    lance_table = None
    logger.info("LanceDB connection closed")