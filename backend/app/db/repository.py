"""Repository for verification data."""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.database import Verification, Claim as ClaimDB, Evidence as EvidenceDB, FactCheck
from app.models.schemas import (
    VerificationResult, VerificationStatus, ClaimVerdict, Verdict,
    Evidence, FactCheckResult, HistoryItem
)


class VerificationRepository:
    """Repository for verification CRUD operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_verification(
        self,
        input_text: str,
        input_url: Optional[str] = None,
    ) -> str:
        """Create a new verification record."""
        verification_id = str(uuid.uuid4())

        verification = Verification(
            id=verification_id,
            input_text=input_text,
            input_url=input_url,
            status=VerificationStatus.PENDING,
            created_at=datetime.utcnow(),
        )

        self.session.add(verification)
        await self.session.commit()

        return verification_id

    async def get_verification(self, verification_id: str) -> Optional[Verification]:
        """Get verification by ID with related data."""
        result = await self.session.execute(
            select(Verification)
            .options(selectinload(Verification.claims).selectinload(ClaimDB.evidence_items))
            .where(Verification.id == verification_id)
        )
        return result.scalar_one_or_none()

    async def update_verification_status(
        self,
        verification_id: str,
        status: VerificationStatus,
        error_message: Optional[str] = None,
    ):
        """Update verification status."""
        result = await self.session.execute(
            select(Verification).where(Verification.id == verification_id)
        )
        verification = result.scalar_one_or_none()

        if verification:
            verification.status = status
            if error_message:
                verification.error_message = error_message
            if status == VerificationStatus.COMPLETED:
                verification.completed_at = datetime.utcnow()
            await self.session.commit()

    async def save_verification_result(self, result: VerificationResult):
        """Save complete verification result to database."""
        # Get or create verification record
        db_verification = await self.get_verification(result.id)

        if not db_verification:
            db_verification = Verification(
                id=result.id,
                input_text=result.input_text,
                input_url=result.input_url,
                created_at=result.created_at,
            )
            self.session.add(db_verification)

        # Update verification fields
        db_verification.status = result.status
        db_verification.overall_verdict = result.overall_verdict
        db_verification.overall_confidence = result.overall_confidence
        db_verification.summary = result.summary
        db_verification.completed_at = result.completed_at

        # Save claims and evidence
        for claim_verdict in result.claims:
            db_claim = ClaimDB(
                id=claim_verdict.claim_id,
                verification_id=result.id,
                text=claim_verdict.claim_text,
                original_context=claim_verdict.claim_text,  # Could be enhanced
                verdict=claim_verdict.verdict,
                confidence_score=claim_verdict.confidence_score,
                explanation=claim_verdict.explanation,
            )
            self.session.add(db_claim)

            # Save evidence
            for evidence in claim_verdict.evidence:
                db_evidence = EvidenceDB(
                    id=evidence.id,
                    claim_id=claim_verdict.claim_id,
                    url=evidence.url,
                    title=evidence.title,
                    content_summary=evidence.content_summary,
                    stance=evidence.stance,
                    credibility_score=evidence.credibility_score,
                    source_type=evidence.source_type,
                )
                self.session.add(db_evidence)

            # Save fact checks
            for fc in claim_verdict.fact_checks:
                db_factcheck = FactCheck(
                    id=str(uuid.uuid4()),
                    claim_id=claim_verdict.claim_id,
                    claim_reviewed=fc.claim_reviewed,
                    rating=fc.rating,
                    publisher=fc.publisher,
                    url=fc.url,
                )
                self.session.add(db_factcheck)

        await self.session.commit()

    async def get_history(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[HistoryItem], int]:
        """Get verification history with pagination."""
        # Count total
        count_result = await self.session.execute(
            select(Verification)
        )
        total = len(count_result.scalars().all())

        # Get page
        offset = (page - 1) * page_size
        result = await self.session.execute(
            select(Verification)
            .options(selectinload(Verification.claims))
            .order_by(desc(Verification.created_at))
            .offset(offset)
            .limit(page_size)
        )
        verifications = result.scalars().all()

        # Convert to history items
        items = []
        for v in verifications:
            items.append(
                HistoryItem(
                    id=v.id,
                    input_preview=v.input_text[:100] + "..." if len(v.input_text) > 100 else v.input_text,
                    overall_verdict=v.overall_verdict,
                    overall_confidence=v.overall_confidence,
                    claims_count=len(v.claims),
                    created_at=v.created_at,
                    completed_at=v.completed_at,
                )
            )

        return items, total

    async def delete_verification(self, verification_id: str) -> bool:
        """Delete a verification and all related data."""
        verification = await self.get_verification(verification_id)
        if verification:
            await self.session.delete(verification)
            await self.session.commit()
            return True
        return False
