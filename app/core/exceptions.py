from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
import structlog
from typing import Dict, Any # <-- ADD THIS LINE


logger = structlog.get_logger()

class DoclingException(Exception):
    """Base exception for Docling application"""
    
    def __init__(self, message: str, status_code: int = 500, details: Dict[str, Any] = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

class DocumentProcessingError(DoclingException):
    """Exception raised during document processing"""
    
    def __init__(self, message: str, document_id: str = None, details: Dict[str, Any] = None):
        self.document_id = document_id
        super().__init__(message, 422, details)

class FileValidationError(DoclingException):
    """Exception raised during file validation"""
    
    def __init__(self, message: str, filename: str = None, details: Dict[str, Any] = None):
        self.filename = filename
        super().__init__(message, 400, details)

class VectorSearchError(DoclingException):
    """Exception raised during vector search operations"""
    
    def __init__(self, message: str, query: str = None, details: Dict[str, Any] = None):
        self.query = query
        super().__init__(message, 500, details)

class ElementExtractionError(DoclingException):
    """Exception raised during element extraction"""

    def __init__(self, message: str, element_type: str = None, details: Dict[str, Any] = None):
        self.element_type = element_type
        super().__init__(message, 422, details)

class SOPMatchingError(DoclingException):
    """Exception raised when matching an SOP rule against a document fails
    (e.g. missing OPENAI_API_KEY, or a malformed LLM response)"""

    def __init__(self, message: str, rule_id: str = None, details: Dict[str, Any] = None):
        self.rule_id = rule_id
        super().__init__(message, 422, details)

async def docling_exception_handler(request: Request, exc: DoclingException):
    """Handle custom Docling exceptions"""
    logger.error(
        "Docling exception occurred",
        exception=exc.__class__.__name__,
        message=exc.message,
        status_code=exc.status_code,
        details=exc.details,
        path=request.url.path
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "details": exc.details,
            "status_code": exc.status_code
        }
    )

async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Handle SQLAlchemy database exceptions"""
    logger.error(
        "Database exception occurred",
        exception=exc.__class__.__name__,
        path=request.url.path,
        details=str(exc)
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "DatabaseError",
            "message": "A database error occurred",
            "status_code": 500
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(
        "Unexpected exception occurred",
        exception=exc.__class__.__name__,
        message=str(exc),
        path=request.url.path
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "status_code": 500
        }
    )
