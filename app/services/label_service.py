import structlog
from typing import List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.label import Label
from ..models.element import Element
from ..schemas.label import LabelCreate, LabelUpdate, LabelSuggestion

logger = structlog.get_logger()

class LabelService:
    """Service for managing element/document labels"""

    async def create_label(self, db: AsyncSession, label_data: LabelCreate) -> Label:
        """Create a new label"""

        label = Label(**label_data.model_dump())
        db.add(label)
        await db.commit()
        await db.refresh(label)

        logger.info("Label created", label_id=str(label.id), element_id=str(label.element_id))
        return label

    async def get_labels_for_document(
        self, db: AsyncSession, document_id: str, skip: int = 0, limit: int = 100
    ) -> List[Label]:
        """Get all labels for a document"""

        result = await db.execute(
            select(Label)
            .where(Label.document_id == document_id)
            .order_by(Label.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_labels_for_element(self, db: AsyncSession, element_id: str) -> List[Label]:
        """Get all labels for an element"""

        result = await db.execute(
            select(Label)
            .where(Label.element_id == element_id)
            .order_by(Label.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_label(
        self, db: AsyncSession, label_id: str, label_update: LabelUpdate
    ) -> Label:
        """Update an existing label"""

        result = await db.execute(select(Label).where(Label.id == label_id))
        label = result.scalar_one_or_none()

        if not label:
            raise ValueError(f"Label {label_id} not found")

        update_data = label_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(label, field, value)

        await db.commit()
        await db.refresh(label)

        logger.info("Label updated", label_id=str(label.id))
        return label

    async def delete_label(self, db: AsyncSession, label_id: str) -> bool:
        """Delete a label. Returns False if it did not exist"""

        result = await db.execute(select(Label).where(Label.id == label_id))
        label = result.scalar_one_or_none()

        if not label:
            return False

        await db.delete(label)
        await db.commit()

        logger.info("Label deleted", label_id=str(label_id))
        return True

    async def suggest_labels(
        self, db: AsyncSession, element_id: str, limit: int = 5
    ) -> List[LabelSuggestion]:
        """Suggest labels based on labels already applied to similar elements"""

        element_result = await db.execute(select(Element).where(Element.id == element_id))
        element = element_result.scalar_one_or_none()

        if not element:
            return []

        conditions = [Element.id != element.id]
        if element.semantic_type:
            conditions.append(Element.semantic_type == element.semantic_type)
        else:
            conditions.append(Element.element_type == element.element_type)

        similar_result = await db.execute(
            select(Label, Element.id)
            .join(Element, Label.element_id == Element.id)
            .where(and_(*conditions))
        )
        rows = similar_result.all()

        if not rows:
            return self._fallback_suggestions(element, limit)

        grouped = {}
        for label, similar_element_id in rows:
            key = (label.label, label.category)
            entry = grouped.setdefault(key, {"count": 0, "element_ids": []})
            entry["count"] += 1
            entry["element_ids"].append(similar_element_id)

        total = sum(entry["count"] for entry in grouped.values())
        ranked = sorted(grouped.items(), key=lambda item: item[1]["count"], reverse=True)

        suggestions = []
        for (label_text, category), entry in ranked[:limit]:
            confidence = min(entry["count"] / total, 1.0)
            suggestions.append(
                LabelSuggestion(
                    suggested_label=label_text,
                    category=category,
                    confidence=round(confidence, 2),
                    reasoning=(
                        f"Applied to {entry['count']} similar element(s) sharing this "
                        f"element's type/semantic classification"
                    ),
                    similar_elements=entry["element_ids"][:5],
                )
            )

        return suggestions

    def _fallback_suggestions(self, element: Element, limit: int) -> List[LabelSuggestion]:
        """Generic heuristic suggestions when no historical labels exist"""

        heuristics = {
            "financial": ("Financial Data", "extract"),
            "temporal": ("Date/Time Reference", "extract"),
            "contact": ("Contact Information", "extract"),
            "structural": ("Section Heading", "extract"),
        }

        suggested_label, category = heuristics.get(
            element.semantic_type or "",
            (f"{element.element_type.title()} Content", "extract"),
        )

        suggestions = [
            LabelSuggestion(
                suggested_label=suggested_label,
                category=category,
                confidence=0.3,
                reasoning="No prior labels found for similar elements; suggestion based on element type",
                similar_elements=[],
            )
        ]

        return suggestions[:limit]
