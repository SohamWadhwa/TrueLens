"""Verification API routes."""

import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from app.api.dependencies import get_repository, rate_limit
from app.db.database import async_session_maker
from app.db.repository import VerificationRepository
from app.models.schemas import (
    VerifyRequest, VerificationResponse, VerificationResult,
    VerificationStatus, HistoryResponse
)
from app.agents.graph import run_verification

router = APIRouter(prefix="/verify", tags=["verification"])


# Store for in-progress verifications (in production, use Redis or database)
_verification_results: dict[str, VerificationResult] = {}


async def _run_verification_task(
    verification_id: str,
    input_text: str,
    input_url: str | None,
):
    """Background task to run verification."""
    # Create a fresh session for the background task
    # (the request session is closed after the response is sent)
    async with async_session_maker() as session:
        repository = VerificationRepository(session)
        
        try:
            # Create status callback to update database during processing
            async def on_status_change(status: VerificationStatus):
                await repository.update_verification_status(verification_id, status)

            # Run the verification graph with status callback
            result = await run_verification(
                input_text=input_text,
                input_url=input_url,
                verification_id=verification_id,
                on_status_change=on_status_change,
            )

            # Save result
            await repository.save_verification_result(result)

            # Store in memory for quick polling
            _verification_results[verification_id] = result

        except Exception as e:
            # Update status to failed
            await repository.update_verification_status(
                verification_id,
                VerificationStatus.FAILED,
                error_message=str(e),
            )


@router.post("", response_model=VerificationResponse)
async def create_verification(
    request: VerifyRequest,
    background_tasks: BackgroundTasks,
    repository: Annotated[VerificationRepository, Depends(get_repository)],
    _: Annotated[None, Depends(rate_limit)],
):
    """
    Submit text for fake news verification.

    Returns a verification ID that can be polled for results.
    """
    # Create verification record
    verification_id = await repository.create_verification(
        input_text=request.text,
        input_url=request.url,
    )

    # Start background verification
    background_tasks.add_task(
        _run_verification_task,
        verification_id,
        request.text,
        request.url,
    )

    return VerificationResponse(
        id=verification_id,
        status=VerificationStatus.PENDING,
        created_at=__import__("datetime").datetime.utcnow(),
        message="Verification started. Poll /verify/{id} for results.",
    )


@router.get("/{verification_id}", response_model=VerificationResult)
async def get_verification(
    verification_id: str,
    repository: Annotated[VerificationRepository, Depends(get_repository)],
):
    """
    Get verification status and results.

    Poll this endpoint to check if verification is complete.
    """
    # Check in-memory cache first
    if verification_id in _verification_results:
        return _verification_results[verification_id]

    # Check database
    db_verification = await repository.get_verification(verification_id)

    if not db_verification:
        raise HTTPException(status_code=404, detail="Verification not found")

    # Convert to result model
    from app.models.schemas import ClaimVerdict, Evidence, FactCheckResult, Verdict

    claims = []
    for db_claim in db_verification.claims:
        evidence = [
            Evidence(
                id=e.id,
                claim_id=e.claim_id,
                url=e.url,
                title=e.title,
                content_summary=e.content_summary,
                stance=e.stance,
                credibility_score=e.credibility_score,
                source_type=e.source_type,
            )
            for e in db_claim.evidence_items
        ]

        claims.append(
            ClaimVerdict(
                claim_id=db_claim.id,
                claim_text=db_claim.text,
                verdict=db_claim.verdict or Verdict.UNVERIFIABLE,
                confidence_score=db_claim.confidence_score or 0.0,
                explanation=db_claim.explanation or "",
                evidence=evidence,
                fact_checks=[],  # Would need to load from db
            )
        )

    return VerificationResult(
        id=db_verification.id,
        status=db_verification.status,
        input_text=db_verification.input_text,
        input_url=db_verification.input_url,
        claims=claims,
        overall_verdict=db_verification.overall_verdict,
        overall_confidence=db_verification.overall_confidence,
        summary=db_verification.summary,
        created_at=db_verification.created_at,
        completed_at=db_verification.completed_at,
    )


@router.post("/sync", response_model=VerificationResult)
async def verify_sync(
    request: VerifyRequest,
    repository: Annotated[VerificationRepository, Depends(get_repository)],
    _: Annotated[None, Depends(rate_limit)],
):
    """
    Synchronous verification - waits for complete result.

    Use this for simpler integrations where you can wait for the full result.
    Note: This may take 30-60 seconds for complex texts.
    """
    # Create verification record
    verification_id = await repository.create_verification(
        input_text=request.text,
        input_url=request.url,
    )

    try:
        # Run verification synchronously
        result = await run_verification(
            input_text=request.text,
            input_url=request.url,
            verification_id=verification_id,
        )

        # Save result
        await repository.save_verification_result(result)

        return result

    except Exception as e:
        await repository.update_verification_status(
            verification_id,
            VerificationStatus.FAILED,
            error_message=str(e),
        )
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")
