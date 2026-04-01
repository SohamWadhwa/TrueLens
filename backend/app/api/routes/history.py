"""History API routes."""

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_repository
from app.db.repository import VerificationRepository
from app.models.schemas import HistoryResponse

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=HistoryResponse)
async def get_history(
    repository: Annotated[VerificationRepository, Depends(get_repository)],
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
):
    """
    Get verification history with pagination.
    """
    items, total = await repository.get_history(page=page, page_size=page_size)

    return HistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/{verification_id}")
async def delete_verification(
    verification_id: str,
    repository: Annotated[VerificationRepository, Depends(get_repository)],
):
    """
    Delete a verification from history.
    """
    success = await repository.delete_verification(verification_id)

    if not success:
        raise HTTPException(status_code=404, detail="Verification not found")

    return {"message": "Verification deleted successfully"}
