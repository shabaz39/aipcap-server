from fastapi import APIRouter

from . import upload, documents, elements, labels, health, sops

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(upload.router, prefix="/upload", tags=["upload"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(elements.router, prefix="/elements", tags=["elements"])
api_router.include_router(labels.router, prefix="/labels", tags=["labels"])
api_router.include_router(sops.router, prefix="/sops", tags=["sops"])