import structlog
from typing import Dict, Any, List
from ..core.exceptions import DocumentProcessingError

logger = structlog.get_logger()

class LayoutAnalyzerService:
    """Service for analyzing document layout using Docling's capabilities"""
    
    async def analyze_layout(self, docling_document) -> Dict[str, Any]:
        """Analyze document layout and structure"""
        
        try:
            logger.info("Starting layout analysis")
            
            layout_info = {
                "total_elements": 0,
                "element_types": {},
                "page_layouts": [],
                "reading_order": [],
                "document_structure": {},
                "layout_confidence": 0.0
            }
            
            # Analyze pages
            if hasattr(docling_document, 'pages'):
                layout_info["total_pages"] = len(docling_document.pages)
                
                for page_num, page in enumerate(docling_document.pages):
                    page_layout = await self._analyze_page_layout(page, page_num + 1)
                    layout_info["page_layouts"].append(page_layout)
                    
                    # Update element type counts
                    for elem_type, count in page_layout.get("element_types", {}).items():
                        layout_info["element_types"][elem_type] = \
                            layout_info["element_types"].get(elem_type, 0) + count
                    
                    layout_info["total_elements"] += page_layout.get("element_count", 0)
            else:
                layout_info["total_pages"] = 1
            
            # Analyze document structure
            layout_info["document_structure"] = await self._analyze_document_structure(
                docling_document
            )
            
            # Calculate overall layout confidence
            layout_info["layout_confidence"] = self._calculate_layout_confidence(layout_info)
            
            logger.info(
                "Layout analysis completed",
                total_pages=layout_info["total_pages"],
                total_elements=layout_info["total_elements"]
            )
            
            return layout_info
            
        except Exception as e:
            logger.error("Layout analysis failed", error=str(e))
            raise DocumentProcessingError(f"Layout analysis failed: {str(e)}")

    async def _analyze_page_layout(self, page, page_number: int) -> Dict[str, Any]:
        """Analyze layout of a single page"""
        
        page_layout = {
            "page_number": page_number,
            "elements": [],
            "element_count": 0,
            "element_types": {},
            "dimensions": None,
            "regions": [],
            "text_blocks": []
        }
        
        # Get page dimensions if available
        if hasattr(page, 'dimensions'):
            page_layout["dimensions"] = getattr(page, 'dimensions')
        elif hasattr(page, 'width') and hasattr(page, 'height'):
            page_layout["dimensions"] = {
                "width": getattr(page, 'width'),
                "height": getattr(page, 'height')
            }
        
        # Analyze page elements
        if hasattr(page, 'elements'):
            for element in page.elements:
                element_info = self._analyze_element_layout(element)
                page_layout["elements"].append(element_info)
                
                # Count element types
                element_type = element_info["type"]
                page_layout["element_types"][element_type] = \
                    page_layout["element_types"].get(element_type, 0) + 1
                
                page_layout["element_count"] += 1
        
        # Identify text regions and reading order
        page_layout["regions"] = self._identify_text_regions(page_layout["elements"])
        page_layout["reading_order"] = self._determine_reading_order(page_layout["elements"])
        
        return page_layout

    def _analyze_element_layout(self, element) -> Dict[str, Any]:
        """Analyze layout properties of a single element"""
        
        element_info = {
            "type": element.__class__.__name__.lower(),
            "bbox": None,
            "area": 0,
            "text_length": 0,
            "properties": {}
        }
        
        # Extract bounding box
        if hasattr(element, 'bbox'):
            bbox = getattr(element, 'bbox')
            if bbox:
                element_info["bbox"] = bbox if isinstance(bbox, dict) else bbox.__dict__
                # Calculate area if bbox is available
                if element_info["bbox"] and all(k in element_info["bbox"] for k in ['x', 'y', 'width', 'height']):
                    element_info["area"] = element_info["bbox"]["width"] * element_info["bbox"]["height"]
        
        # Extract text length
        if hasattr(element, 'text'):
            text = getattr(element, 'text', '')
            element_info["text_length"] = len(text) if text else 0
            # Truncate text for preview
            element_info["text_preview"] = text[:100] + "..." if len(text) > 100 else text
        
        # Extract layout properties
        layout_props = ['font_size', 'font_family', 'color', 'style', 'alignment']
        for prop in layout_props:
            if hasattr(element, prop):
                element_info["properties"][prop] = getattr(element, prop)
        
        return element_info

    def _identify_text_regions(self, elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify coherent text regions on the page"""
        
        regions = []
        text_elements = [e for e in elements if e["type"] in ["text", "paragraph"]]
        
        # Simple region identification based on proximity
        # This is a simplified implementation - could be enhanced with clustering algorithms
        
        if text_elements:
            regions.append({
                "type": "main_content",
                "element_count": len(text_elements),
                "total_text_length": sum(e["text_length"] for e in text_elements)
            })
        
        return regions

    def _determine_reading_order(self, elements: List[Dict[str, Any]]) -> List[int]:
        """Determine reading order of elements"""
        
        # Simple top-to-bottom, left-to-right ordering
        # This could be enhanced with more sophisticated algorithms
        
        elements_with_index = [(i, elem) for i, elem in enumerate(elements)]
        
        # Sort by bbox if available
        def sort_key(item):
            _, elem = item
            bbox = elem.get("bbox")
            if bbox and "y" in bbox and "x" in bbox:
                return (bbox["y"], bbox["x"])  # Top-to-bottom, left-to-right
            return (0, 0)
        
        sorted_elements = sorted(elements_with_index, key=sort_key)
        return [i for i, _ in sorted_elements]

    async def _analyze_document_structure(self, docling_document) -> Dict[str, Any]:
        """Analyze overall document structure"""
        
        structure = {
            "has_header": False,
            "has_footer": False,
            "has_toc": False,
            "section_count": 0,
            "hierarchy_levels": 0,
            "document_type": "unknown"
        }
        
        # Analyze document-level properties
        if hasattr(docling_document, 'metadata'):
            metadata = getattr(docling_document, 'metadata', {})
            structure["document_metadata"] = metadata
        
        # Simple document type detection
        structure["document_type"] = self._classify_document_type(docling_document)
        
        return structure

    def _classify_document_type(self, docling_document) -> str:
        """Classify the type of document"""
        
        # Simple classification based on content patterns
        # This could be enhanced with ML models
        
        if hasattr(docling_document, 'pages') and len(docling_document.pages) > 10:
            return "report"
        elif hasattr(docling_document, 'tables') and len(getattr(docling_document, 'tables', [])) > 3:
            return "financial"
        else:
            return "document"

    def _calculate_layout_confidence(self, layout_info: Dict[str, Any]) -> float:
        """Calculate confidence in layout analysis"""
        
        confidence = 0.5  # Base confidence
        
        # Increase confidence based on structure quality
        if layout_info["total_elements"] > 0:
            confidence += 0.2
        
        if layout_info.get("document_structure", {}).get("document_type") != "unknown":
            confidence += 0.1
        
        if len(layout_info.get("element_types", {})) > 1:
            confidence += 0.2
        
        return min(confidence, 1.0)