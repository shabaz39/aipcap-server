import structlog
import pandas as pd
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime

from ..core.exceptions import ElementExtractionError

logger = structlog.get_logger()

class TableExtractorService:
    """Service for extracting tables from documents"""
    
    async def extract_tables(self, docling_document) -> List[Dict[str, Any]]:
        """Extract and structure tables from Docling document"""

        try:
            logger.info("Starting table extraction")

            tables = []
            table_counter = 0

            if hasattr(docling_document, 'tables'):
                for table in docling_document.tables:
                    table_data = await self._process_docling_table(table, table_counter, docling_document)
                    if table_data:
                        tables.append(table_data)
                        table_counter += 1

            logger.info(f"Table extraction completed, found {len(tables)} tables")
            return tables

        except Exception as e:
            logger.error("Table extraction failed", error=str(e))
            raise ElementExtractionError(f"Table extraction failed: {str(e)}", "table")

    async def _process_docling_table(self, table, table_index: int, docling_document) -> Optional[Dict[str, Any]]:
        """Process a Docling TableItem object"""

        try:
            prov = getattr(table, 'prov', None)
            page_number = prov[0].page_no if prov else 1
            bbox = self._extract_bbox_from_object(table)

            table_data = {
                "id": str(uuid.uuid4()),
                "element_type": "table",
                "element_index": table_index,
                "page_number": page_number,
                "content": "",
                "table_data": None,
                "table_rows": 0,
                "table_columns": 0,
                "has_header": False,
                "extraction_confidence": 0.8,
                "bbox": bbox,
                "created_at": datetime.utcnow().isoformat()
            }

            df = table.export_to_dataframe(docling_document)
            processed_data = await self._process_table_data(df)

            if processed_data:
                table_data.update(processed_data)
                table_data["content"] = self._generate_table_text(processed_data["table_data"])

            return table_data

        except Exception as e:
            logger.warning(f"Failed to process table {table_index}", error=str(e))
            return None

    async def _process_table_data(self, df: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """Process a pandas DataFrame (from TableItem.export_to_dataframe) into structured format"""

        try:
            if df.empty:
                return None

            return {
                "table_data": df.to_dict(orient="records"),
                "table_rows": len(df),
                "table_columns": len(df.columns),
                "has_header": bool(len(df.columns)) and not all(
                    str(col).startswith("Unnamed") for col in df.columns
                ),
            }

        except Exception as e:
            logger.warning("Failed to process table data", error=str(e))
            return None

    def _generate_table_text(self, table_data: Optional[List[Dict[str, Any]]]) -> str:
        """Render structured table data as readable text"""

        if not table_data:
            return ""

        lines = [" | ".join(str(value) for value in row.values()) for row in table_data]
        return "\n".join(lines)

    def _extract_bbox_from_object(self, obj) -> Optional[Dict[str, float]]:
        """Extract bounding box coordinates from an item's provenance"""

        prov = getattr(obj, 'prov', None)
        if not prov or prov[0].bbox is None:
            return None
        bbox = prov[0].bbox
        return {"l": bbox.l, "t": bbox.t, "r": bbox.r, "b": bbox.b}