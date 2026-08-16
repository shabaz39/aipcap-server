import structlog
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

from ..core.exceptions import ElementExtractionError

logger = structlog.get_logger()

class FormExtractorService:
    """Service for extracting form fields from documents"""

    async def extract_forms(self, docling_document) -> List[Dict[str, Any]]:
        """Extract and structure form fields from a Docling document"""

        try:
            logger.info("Starting form extraction")

            forms = []
            form_counter = 0

            # Method 1: Direct form access (if available)
            if hasattr(docling_document, 'forms'):
                docling_forms = getattr(docling_document, 'forms', [])
                for form in docling_forms:
                    form_data = await self._process_docling_form(form, form_counter)
                    if form_data:
                        forms.append(form_data)
                        form_counter += 1

            # Method 2: Extract from pages
            if hasattr(docling_document, 'pages'):
                for page_num, page in enumerate(docling_document.pages):
                    page_forms = await self._extract_forms_from_page(page, page_num + 1, form_counter)
                    forms.extend(page_forms)
                    form_counter += len(page_forms)

            logger.info(f"Form extraction completed, found {len(forms)} form fields")
            return forms

        except Exception as e:
            logger.error("Form extraction failed", error=str(e))
            raise ElementExtractionError(f"Form extraction failed: {str(e)}", "form")

    async def _process_docling_form(self, form, form_index: int) -> Optional[Dict[str, Any]]:
        """Process a Docling form object"""

        try:
            form_data = {
                "id": str(uuid.uuid4()),
                "element_type": "form",
                "element_index": form_index,
                "page_number": getattr(form, 'page_number', 1),
                "content": self._extract_text_from_element(form),
                "form_fields": self._extract_form_fields(form),
                "field_type": self._determine_field_type(form),
                "field_value": self._extract_field_value(form),
                "extraction_confidence": 0.8,
                "bbox": self._extract_bbox_from_object(form),
                "created_at": datetime.utcnow().isoformat()
            }

            return form_data

        except Exception as e:
            logger.warning(f"Failed to process form {form_index}", error=str(e))
            return None

    async def _extract_forms_from_page(self, page, page_number: int, start_index: int) -> List[Dict[str, Any]]:
        """Extract form fields from a page"""

        forms = []
        form_index = start_index

        if hasattr(page, 'elements'):
            for element in page.elements:
                if self._is_form_element(element):
                    form_data = await self._process_page_form_element(element, form_index, page_number)
                    if form_data:
                        forms.append(form_data)
                        form_index += 1

        return forms

    def _is_form_element(self, element) -> bool:
        """Check if element represents a form field"""

        element_class = element.__class__.__name__.lower()
        if 'form' in element_class or 'field' in element_class or 'checkbox' in element_class:
            return True

        if hasattr(element, 'type'):
            element_type = str(getattr(element, 'type', '')).lower()
            return 'form' in element_type or 'field' in element_type

        return False

    async def _process_page_form_element(self, element, form_index: int, page_number: int) -> Optional[Dict[str, Any]]:
        """Process a form field element from a page"""

        try:
            form_data = {
                "id": str(uuid.uuid4()),
                "element_type": "form",
                "element_index": form_index,
                "page_number": page_number,
                "content": self._extract_text_from_element(element),
                "form_fields": self._extract_form_fields(element),
                "field_type": self._determine_field_type(element),
                "field_value": self._extract_field_value(element),
                "extraction_confidence": 0.7,
                "bbox": self._extract_bbox_from_object(element),
                "created_at": datetime.utcnow().isoformat()
            }

            return form_data

        except Exception as e:
            logger.warning("Failed to process form element", error=str(e))
            return None

    def _extract_form_fields(self, element) -> Dict[str, Any]:
        """Extract structured field metadata from a form element"""

        fields = {}

        for prop in ['name', 'label', 'placeholder', 'required', 'options']:
            if hasattr(element, prop):
                fields[prop] = getattr(element, prop)

        return fields

    def _determine_field_type(self, element) -> str:
        """Determine the type of form field"""

        if hasattr(element, 'field_type'):
            return getattr(element, 'field_type') or 'text'

        element_class = element.__class__.__name__.lower()
        if 'checkbox' in element_class:
            return 'checkbox'
        elif 'radio' in element_class:
            return 'radio'
        elif 'select' in element_class or 'dropdown' in element_class:
            return 'select'
        elif 'date' in element_class:
            return 'date'
        elif 'signature' in element_class:
            return 'signature'

        return 'text'

    def _extract_field_value(self, element) -> Optional[str]:
        """Extract the current value of a form field"""

        if hasattr(element, 'value'):
            value = getattr(element, 'value')
            return str(value) if value is not None else None

        return None

    def _extract_text_from_element(self, element) -> str:
        """Extract raw text content from an element"""

        if hasattr(element, 'text'):
            return getattr(element, 'text', '') or ''
        elif hasattr(element, 'content'):
            return getattr(element, 'content', '') or ''

        return str(element)

    def _extract_bbox_from_object(self, obj) -> Optional[Dict[str, float]]:
        """Extract bounding box coordinates"""

        if hasattr(obj, 'bbox'):
            bbox = getattr(obj, 'bbox')
            if bbox and hasattr(bbox, '__dict__'):
                return bbox.__dict__
            elif isinstance(bbox, dict):
                return bbox

        return None
