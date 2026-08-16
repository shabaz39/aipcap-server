import asyncio
import json
import structlog
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..core.exceptions import SOPMatchingError
from ..models.sop import SOP
from ..models.sop_rule import SOPRule
from ..models.sop_rule_match import SOPRuleMatch
from ..models.element import Element
from ..schemas.sop import SOPCreate, SOPRuleCreate, SOPRuleUpdate

logger = structlog.get_logger()

_MAX_CONTENT_CHARS = 200


class _LLMMatchResult(BaseModel):
    matched_element_id: Optional[str] = None
    extracted_value: Optional[str] = None
    confidence: Optional[float] = None
    status: str
    reasoning: Optional[str] = None


class SOPService:
    """Service for managing SOPs, their rules, and rule-to-document evaluation"""

    def __init__(self):
        self.llm_client = None
        if settings.OPENAI_API_KEY:
            import openai
            self.llm_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

    # --- SOP CRUD ---

    async def create_sop(self, db: AsyncSession, data: SOPCreate) -> SOP:
        sop = SOP(**data.model_dump())
        db.add(sop)
        await db.commit()
        await db.refresh(sop)
        return sop

    async def list_sops(self, db: AsyncSession) -> List[SOP]:
        result = await db.execute(select(SOP).order_by(SOP.created_at.desc()))
        return list(result.scalars().all())

    async def delete_sop(self, db: AsyncSession, sop_id: str) -> bool:
        result = await db.execute(select(SOP).where(SOP.id == sop_id))
        sop = result.scalar_one_or_none()
        if not sop:
            return False

        await db.delete(sop)
        await db.commit()
        return True

    async def get_sop_with_rules(self, db: AsyncSession, sop_id: str) -> Optional[SOP]:
        result = await db.execute(
            select(SOP).options(selectinload(SOP.rules)).where(SOP.id == sop_id)
        )
        return result.scalar_one_or_none()

    # --- SOPRule CRUD ---

    async def create_rule(self, db: AsyncSession, sop_id: str, data: SOPRuleCreate) -> SOPRule:
        rule = SOPRule(sop_id=sop_id, **data.model_dump())
        db.add(rule)
        await db.commit()
        await db.refresh(rule)
        return rule

    async def update_rule(self, db: AsyncSession, rule_id: str, data: SOPRuleUpdate) -> Optional[SOPRule]:
        result = await db.execute(select(SOPRule).where(SOPRule.id == rule_id))
        rule = result.scalar_one_or_none()
        if not rule:
            return None

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(rule, field, value)

        await db.commit()
        await db.refresh(rule)
        return rule

    async def delete_rule(self, db: AsyncSession, rule_id: str) -> bool:
        result = await db.execute(select(SOPRule).where(SOPRule.id == rule_id))
        rule = result.scalar_one_or_none()
        if not rule:
            return False

        await db.delete(rule)
        await db.commit()
        return True

    # --- Evaluation ---

    async def evaluate(self, db: AsyncSession, sop_id: str, document_id: str) -> List[SOPRuleMatch]:
        """Evaluate every rule in an SOP against a document's extracted elements
        using an LLM, persisting one SOPRuleMatch per rule."""

        if not self.llm_client:
            raise SOPMatchingError(
                "OPENAI_API_KEY is not configured on the server — set it in server/.env to enable SOP evaluation."
            )

        rules_result = await db.execute(
            select(SOPRule).where(SOPRule.sop_id == sop_id).order_by(SOPRule.order_index, SOPRule.created_at)
        )
        rules = list(rules_result.scalars().all())
        if not rules:
            return []

        elements_result = await db.execute(
            select(Element).where(Element.document_id == document_id).order_by(Element.page_number, Element.element_index)
        )
        elements = list(elements_result.scalars().all())

        element_catalog = "\n".join(
            f"{el.id} | {el.element_type} | {(el.content or '')[:_MAX_CONTENT_CHARS]}"
            for el in elements
        )
        elements_by_id = {str(el.id): el for el in elements}

        matches: List[SOPRuleMatch] = []
        for rule in rules:
            llm_result = await self._match_rule(rule, element_catalog)

            matched_element_id = None
            if llm_result.matched_element_id and llm_result.matched_element_id in elements_by_id:
                matched_element_id = llm_result.matched_element_id

            match = SOPRuleMatch(
                sop_id=sop_id,
                rule_id=rule.id,
                document_id=document_id,
                matched_element_id=matched_element_id,
                status=llm_result.status,
                extracted_value=llm_result.extracted_value,
                confidence=llm_result.confidence,
                reasoning=llm_result.reasoning,
                evaluated_at=datetime.utcnow(),
            )
            db.add(match)
            matches.append(match)

        await db.commit()
        for match in matches:
            await db.refresh(match)

        return matches

    async def get_latest_evaluation(
        self, db: AsyncSession, sop_id: str, document_id: str
    ) -> List[SOPRuleMatch]:
        """Most recent persisted match per rule for this SOP/document pair."""

        result = await db.execute(
            select(SOPRuleMatch)
            .where(SOPRuleMatch.sop_id == sop_id, SOPRuleMatch.document_id == document_id)
            .order_by(SOPRuleMatch.evaluated_at.desc())
        )
        all_matches = list(result.scalars().all())

        latest_by_rule = {}
        for match in all_matches:
            if match.rule_id not in latest_by_rule:
                latest_by_rule[match.rule_id] = match

        return list(latest_by_rule.values())

    async def _match_rule(self, rule: SOPRule, element_catalog: str) -> _LLMMatchResult:
        prompt_parts = [
            f'Rule: "{rule.name}"',
            f'Description: "{rule.description}"',
        ]
        if rule.validation_hint:
            prompt_parts.append(f'Validation hint: {rule.validation_hint}')
        if rule.example_content:
            prompt_parts.append(f'Example from a reference document: "{rule.example_content}"')

        prompt_parts.append(
            "\nDocument elements (id | type | content, truncated):\n" + (element_catalog or "(no elements extracted)")
        )
        prompt_parts.append(
            '\nReturn JSON exactly matching this shape:\n'
            '{"matched_element_id": string|null, "extracted_value": string|null, '
            '"confidence": number (0-1), "status": "found"|"warning"|"missing", "reasoning": string}\n'
            '- "found": a clear match exists and satisfies the validation hint (if any).\n'
            '- "warning": a plausible match exists but fails the hint, or is ambiguous.\n'
            '- "missing": no matching element.'
        )
        user_prompt = "\n".join(prompt_parts)

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.llm_client.chat.completions.create(
                    model=settings.OPENAI_CHAT_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are matching a compliance rule to elements extracted from a "
                                        "document. Respond with strict JSON only.",
                        },
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                ),
            )
            raw = response.choices[0].message.content
        except Exception as e:
            logger.error("SOP rule matching LLM call failed", rule_id=str(rule.id), error=str(e))
            raise SOPMatchingError(f"LLM call failed: {str(e)}", rule_id=str(rule.id))

        try:
            parsed = json.loads(raw)
            return _LLMMatchResult(**parsed)
        except (json.JSONDecodeError, ValidationError) as e:
            logger.error("SOP rule matching returned malformed JSON", rule_id=str(rule.id), raw=raw, error=str(e))
            raise SOPMatchingError(f"Malformed LLM response: {str(e)}", rule_id=str(rule.id))
