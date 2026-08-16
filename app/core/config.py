from pydantic_settings import BaseSettings
from typing import List, Optional, Union
import os
from pathlib import Path

class Settings(BaseSettings):
    # Application Settings
    ENV: str = "development"
    DEBUG: bool = True
    API_TITLE: str = "Docling Document Processing API"
    API_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Security
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Database Configuration
    DATABASE_URL: str = "postgresql://docling_user:docling_pass@localhost:5432/docling_db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    
    # Vector Database (LanceDB)
    LANCEDB_PATH: str = "./data/vector_db"
    LANCEDB_TABLE_NAME: str = "document_embeddings"
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "text-embedding-3-large"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_MAX_TOKENS: int = 8191
    
    # File Upload Configuration
    MAX_FILE_SIZE: int = 52428800  # 50MB
    UPLOAD_DIR: str = "./data/uploads"
    PROCESSED_DIR: str = "./data/processed"
    CACHE_DIR: str = "./data/cache"
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "docx", "doc", "xlsx", "xls", "png", "jpg", "jpeg", "tiff", "bmp"]
    
    # Background Job Configuration
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE: str = "./logs/app.log"
    
    # Docling Configuration
    DOCLING_CACHE_DIR: str = "./data/docling_cache"
    DOCLING_MODEL_CACHE: bool = True
    DOCLING_OCR_ENABLED: bool = True
    
    # Performance Settings
    WORKERS: int = 4
    WORKER_CONNECTIONS: int = 1000
    KEEPALIVE: int = 2
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = False

    @property
    def database_url_async(self) -> str:
        """Convert sync database URL to async"""
        if self.DATABASE_URL.startswith("postgresql://"):
            return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
        return self.DATABASE_URL

    def create_directories(self):
        """Create necessary directories"""
        directories = [
            self.UPLOAD_DIR,
            self.PROCESSED_DIR,
            self.CACHE_DIR,
            self.LANCEDB_PATH,
            self.DOCLING_CACHE_DIR,
            os.path.dirname(self.LOG_FILE)
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# Create directories on import
settings.create_directories()
