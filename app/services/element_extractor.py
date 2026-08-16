import structlog
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

from ..core.exceptions import ElementExtractionError
from .table_extractor import TableExtractorService
from .form_extractor import FormExtractorService

logger = structlog.get_logger()

# Maps docling's DocItemLabel values to our internal element_type values.
# Anything not listed here (paragraph, list_item, formula, code, etc.) falls back to 'text'.
_LABEL_TO_ELEMENT_TYPE = {
    "section_header": "header",
    "title": "header",
    "page_header": "header",
    "page_footer": "footer",
    "table": "table",
    "picture": "image",
    "chart": "image",
}


class ElementExtractorService:
    """Service for extracting elements from Docling documents"""

    def __init__(self):
        self.table_extractor = TableExtractorService()
        self.form_extractor = FormExtractorService()

    async def extract_elements(
        self,
        docling_document,
        document_id: str
    ) -> List[Dict[str, Any]]:
        """Extract all elements from a Docling document.

        docling_document.pages is only page metadata (size, page number) — the
        actual content lives in flat lists on the document: .texts, .tables,
        .pictures. There is no page.elements to iterate.
        """

        try:
            logger.info("Starting element extraction", document_id=document_id)

            elements = []
            element_counter = 0

            if hasattr(docling_document, 'texts'):
                for text_item in docling_document.texts:
                    elements.append(self._build_text_element(text_item, element_counter))
                    element_counter += 1

            if hasattr(docling_document, 'pictures'):
                for picture_item in docling_document.pictures:
                    elements.append(self._build_picture_element(picture_item, element_counter))
                    element_counter += 1

            # Extract tables specifically
            tables = await self.table_extractor.extract_tables(docling_document)
            for table in tables:
                table['document_id'] = document_id
                table['element_index'] = element_counter
                elements.append(table)
                element_counter += 1

            # Extract forms specifically
            forms = await self.form_extractor.extract_forms(docling_document)
            for form in forms:
                form['document_id'] = document_id
                form['element_index'] = element_counter
                elements.append(form)
                element_counter += 1

            logger.info(
                "Element extraction completed",
                document_id=document_id,
                total_elements=len(elements)
            )

            return elements

        except Exception as e:
            logger.error(
                "Element extraction failed",
                document_id=document_id,
                error=str(e)
            )
            raise ElementExtractionError(
                message=f"Failed to extract elements: {str(e)}",
                details={"document_id": document_id}
            )

    def _build_text_element(self, item, element_index: int) -> Dict[str, Any]:
        """Build an element dict from a docling text item (TextItem/SectionHeaderItem/etc.)"""

        content = getattr(item, 'text', '') or ''
        bbox = self._extract_prov_bbox(item)
        page_number = self._extract_prov_page(item)

        return {
            "id": str(uuid.uuid4()),
            "element_type": self._map_label_to_element_type(item),
            "element_index": element_index,
            "page_number": page_number,
            "content": content,
            "raw_content": content,
            "bbox": bbox,
            "layout_metadata": {"label": self._label_value(item)},
            "extraction_confidence": 0.9 if bbox else 0.75,
            "semantic_type": self._determine_semantic_type(content),
            "features": self._extract_features(content),
            "created_at": datetime.utcnow().isoformat()
        }

    def _build_picture_element(self, item, element_index: int) -> Dict[str, Any]:
        """Build an element dict from a docling PictureItem, including classification
        (logo/signature/stamp/chart/etc.) when do_picture_classification is enabled."""

        bbox = self._extract_prov_bbox(item)
        page_number = self._extract_prov_page(item)
        classification = self._extract_classification(item)

        return {
            "id": str(uuid.uuid4()),
            "element_type": "image",
            "element_index": element_index,
            "page_number": page_number,
            "content": classification["top_class"] if classification else None,
            "raw_content": None,
            "bbox": bbox,
            "layout_metadata": {"label": self._label_value(item)},
            "extraction_confidence": classification["confidence"] if classification else 0.6,
            "semantic_type": classification["top_class"] if classification else None,
            "features": {"classification": classification} if classification else {},
            "created_at": datetime.utcnow().isoformat()
        }

    def _extract_classification(self, item) -> Optional[Dict[str, Any]]:
        """Pull the top predicted picture class (e.g. 'signature', 'logo', 'stamp') from
        a PictureItem's annotations, if picture classification was run."""

        for annotation in getattr(item, 'annotations', None) or []:
            predicted = getattr(annotation, 'predicted_classes', None)
            if predicted:
                top = max(predicted, key=lambda c: c.confidence)
                return {
                    "top_class": top.class_name,
                    "confidence": top.confidence,
                    "all_classes": [
                        {"class_name": c.class_name, "confidence": c.confidence} for c in predicted
                    ],
                }
        return None

    def _label_value(self, item) -> str:
        label = getattr(item, 'label', None)
        return label.value if hasattr(label, 'value') else str(label)

    def _map_label_to_element_type(self, item) -> str:
        return _LABEL_TO_ELEMENT_TYPE.get(self._label_value(item), "text")

    def _extract_prov_page(self, item) -> int:
        prov = getattr(item, 'prov', None)
        if prov:
            return prov[0].page_no
        return 1

    def _extract_prov_bbox(self, item) -> Optional[Dict[str, float]]:
        prov = getattr(item, 'prov', None)
        if not prov or prov[0].bbox is None:
            return None
        bbox = prov[0].bbox
        return {"l": bbox.l, "t": bbox.t, "r": bbox.r, "b": bbox.b}

    def _determine_semantic_type(self, content: str) -> Optional[str]:
        """Determine semantic type of element using heuristics"""

        content_lower = content.lower()

        if any(word in content_lower for word in ['total', 'sum', 'amount', 'revenue']):
            return 'financial'
        elif any(word in content_lower for word in ['date', 'time', 'deadline', 'schedule']):
            return 'temporal'
        elif any(word in content_lower for word in ['name', 'address', 'phone', 'email']):
            return 'contact'
        elif any(word in content_lower for word in ['title', 'heading', 'section']):
            return 'structural'

        return None

    def _extract_features(self, content: str) -> Dict[str, Any]:
        """Extract features for machine learning"""

        return {
            "char_count": len(content),
            "word_count": len(content.split()) if content else 0,
            "has_numbers": any(char.isdigit() for char in content),
            "has_special_chars": any(char in "!@#$%^&*()[]{}|;:,.<>?" for char in content),
            "is_uppercase": content.isupper() if content else False,
            "is_title_case": content.istitle() if content else False,
        }
