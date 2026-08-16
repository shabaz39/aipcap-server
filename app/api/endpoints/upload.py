from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
import structlog
from typing import Dict, Any

from ...db.database import get_db, async_session_factory
from ...services.file_handler import FileHandlerService
from ...services.document_processor import DocumentProcessorService
from ...models.document import Document
from ...models.element import Element
from ...models.job import ProcessingJob
from ...schemas.document import DocumentCreate, DocumentResponse
from ...schemas.job import JobResponse
from ...core.exceptions import FileValidationError, DocumentProcessingError

router = APIRouter()
logger = structlog.get_logger()

file_handler = FileHandlerService()
document_processor = DocumentProcessorService()

@router.post("/", response_model=Dict[str, Any])
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload and start processing a document"""
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Save uploaded file
        file_path = await file_handler.save_uploaded_file(
            file_content, 
            file.filename or "unnamed_file"
        )
        
        # Create document record
        document_data = DocumentCreate(
            filename=file.filename or "unnamed_file",
            original_filename=file.filename or "unnamed_file",
            file_type=file.content_type or "application/octet-stream",
            file_size=len(file_content),
            file_path=file_path
        )
        
        document = Document(**document_data.model_dump(exclude={"processing_config"}))
        db.add(document)
        await db.commit()
        await db.refresh(document)
        
        # Create processing job
        job = ProcessingJob(
            document_id=document.id,
            job_type="document_processing",
            status="pending"
        )
        db.add(job)
        await db.commit()
        await db.refresh(job)
        
        # Start background processing
        background_tasks.add_task(
            process_document_background,
            str(job.id),
            str(document.id),
            file_path
        )
        
        logger.info(
            "Document upload successful",
            document_id=str(document.id),
            job_id=str(job.id),
            filename=file.filename
        )
        
        return {
            "document_id": str(document.id),
            "job_id": str(job.id),
            "status": "processing_started",
            "filename": file.filename
        }
        
    except FileValidationError as e:
        logger.error("File validation failed", filename=file.filename, error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Document upload failed", filename=file.filename, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to upload document")

async def process_document_background(
    job_id: str,
    document_id: str,
    file_path: str
):
    """Background task to process document.

    Opens its own DB session rather than reusing the request-scoped one,
    since that session is closed by get_db()'s cleanup as soon as the
    upload endpoint returns a response, which happens before this task runs.
    """

    job = None

    async with async_session_factory() as db:
        try:
            # Update job status
            job = await db.get(ProcessingJob, job_id)
            if job:
                job.status = "processing"
                job.progress = 10
                await db.commit()

            # Get document
            document = await db.get(Document, document_id)
            if not document:
                raise DocumentProcessingError("Document not found")

            # Process document
            document_data = DocumentCreate(
                filename=document.filename,
                original_filename=document.original_filename,
                file_type=document.file_type,
                file_size=document.file_size,
                file_path=file_path
            )

            result = await document_processor.process_document(
                file_path,
                document_data,
                job_id
            )

            # Update document with results
            document.processing_status = "completed"
            document.total_pages = result["total_pages"]
            document.total_elements = result["total_elements"]
            document.word_count = result["word_count"]
            document.has_tables = result["has_tables"]
            document.has_forms = result["has_forms"]
            document.has_images = result["has_images"]
            document.text_content = result["text_content"]
            document.layout_analysis = result["layout_analysis"]
            document.processing_confidence = result["processing_confidence"]

            # Persist extracted elements
            for elem in result["elements"]:
                db.add(Element(
                    document_id=document.id,
                    element_type=elem["element_type"],
                    element_index=elem["element_index"],
                    page_number=elem["page_number"],
                    content=elem.get("content"),
                    raw_content=elem.get("raw_content"),
                    bbox=elem.get("bbox"),
                    layout_metadata=elem.get("layout_metadata"),
                    table_data=elem.get("table_data"),
                    table_rows=elem.get("table_rows"),
                    table_columns=elem.get("table_columns"),
                    has_header=elem.get("has_header", False),
                    form_fields=elem.get("form_fields"),
                    field_type=elem.get("field_type"),
                    field_value=elem.get("field_value"),
                    extraction_confidence=elem.get("extraction_confidence"),
                    semantic_type=elem.get("semantic_type"),
                    features=elem.get("features"),
                ))

            # Update job
            if job:
                job.status = "completed"
                job.progress = 100
                job.result = {"processing_time": result["processing_time"]}

            await db.commit()

            logger.info("Document processing completed", document_id=document_id, job_id=job_id)

        except Exception as e:
            logger.error("Background processing failed", document_id=document_id, error=str(e))

            # Update job with error
            if job:
                job.status = "failed"
                job.error_message = str(e)

            # Update document so clients polling its status don't wait forever
            failed_document = await db.get(Document, document_id)
            if failed_document:
                failed_document.processing_status = "failed"
                failed_document.processing_error = str(e)

            await db.commit()
