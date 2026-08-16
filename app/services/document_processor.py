import asyncio
import structlog
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.chunking import HybridChunker

from ..core.config import settings
from ..core.exceptions import DocumentProcessingError
from ..models.document import Document
from ..models.element import Element
from ..models.job import ProcessingJob
from ..schemas.document import DocumentCreate, DocumentUpdate
from ..schemas.element import ElementCreate
from .element_extractor import ElementExtractorService
from .layout_analyzer import LayoutAnalyzerService
from .file_handler import FileHandlerService

logger = structlog.get_logger()

class DocumentProcessorService:
    """Service for processing documents with Docling"""
    
    def __init__(self):
        # Classifies detected picture regions (logo, signature, stamp, chart, etc.)
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_picture_classification = True
        self.converter = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
        )
        self.element_extractor = ElementExtractorService()
        self.layout_analyzer = LayoutAnalyzerService()
        self.file_handler = FileHandlerService()
        
        # Setup chunker for text processing
        try:
            import tiktoken
            from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer

            tokenizer = OpenAITokenizer(
                tokenizer=tiktoken.get_encoding("cl100k_base"),
                max_tokens=settings.OPENAI_MAX_TOKENS,
            )
            self.chunker = HybridChunker(
                tokenizer=tokenizer,
                merge_peers=True,
            )
        except ImportError:
            logger.warning("OpenAI tokenizer not available, chunking disabled")
            self.chunker = None

    async def process_document(
        self, 
        file_path: str, 
        document_data: DocumentCreate,
        job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process a document using Docling"""
        
        processing_start = datetime.utcnow()
        
        try:
            logger.info(
                "Starting document processing",
                file_path=file_path,
                filename=document_data.filename,
                job_id=job_id
            )
            
            # Step 1: Convert document using Docling
            conversion_result = await self._convert_document(file_path)
            docling_document = conversion_result.document
            
            # Step 2: Analyze layout and structure
            layout_analysis = await self.layout_analyzer.analyze_layout(docling_document)
            
            # Step 3: Extract elements
            elements_data = await self.element_extractor.extract_elements(
                docling_document, 
                str(uuid.uuid4())  # Temporary document ID
            )
            
            # Step 4: Get text content
            text_content = docling_document.export_to_markdown()
            
            # Step 5: Calculate processing metrics
            processing_time = (datetime.utcnow() - processing_start).total_seconds()
            
            # Step 6: Prepare result
            result = {
                "layout_analysis": layout_analysis,
                "elements": elements_data,
                "text_content": text_content,
                "total_pages": layout_analysis.get("total_pages", 1),
                "total_elements": len(elements_data),
                "word_count": self._count_words(text_content),
                "has_tables": any(e["element_type"] == "table" for e in elements_data),
                "has_forms": any(e["element_type"] == "form" for e in elements_data),
                "has_images": any(e["element_type"] == "image" for e in elements_data),
                "processing_time": processing_time,
                "processing_confidence": self._calculate_confidence(elements_data),
            }
            
            logger.info(
                "Document processing completed successfully",
                filename=document_data.filename,
                processing_time=processing_time,
                total_elements=result["total_elements"]
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "Document processing failed",
                filename=document_data.filename,
                error=str(e),
                job_id=job_id
            )
            raise DocumentProcessingError(
                message=f"Failed to process document: {str(e)}",
                details={"file_path": file_path, "job_id": job_id}
            )

    async def _convert_document(self, file_path: str):
        """Convert document using Docling"""
        try:
            # Run conversion in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, 
                self.converter.convert, 
                file_path
            )
            return result
        except Exception as e:
            raise DocumentProcessingError(f"Docling conversion failed: {str(e)}")

    def _count_words(self, text: str) -> int:
        """Count words in text"""
        if not text:
            return 0
        return len(text.split())

    def _calculate_confidence(self, elements_data: List[Dict[str, Any]]) -> float:
        """Calculate overall processing confidence"""
        if not elements_data:
            return 0.0
        
        confidences = [
            elem.get("extraction_confidence", 0.0) 
            for elem in elements_data 
            if elem.get("extraction_confidence") is not None
        ]
        
        if not confidences:
            return 0.8  # Default confidence if no individual confidences
        
        return sum(confidences) / len(confidences)

    async def reprocess_document(
        self, 
        document_id: str, 
        processing_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Reprocess an existing document with new configuration"""
        
        # This would typically fetch the document from database
        # and reprocess with new settings
        logger.info("Reprocessing document", document_id=document_id)
        
        # Implementation would go here
        raise NotImplementedError("Reprocessing not yet implemented")