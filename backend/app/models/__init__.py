"""Models package."""

from .schemas import (
    ClaimType,
    Verdict,
    VerificationStatus,
    EvidenceStance,
    VerifyRequest,
    Claim,
    SearchResult,
    FactCheckResult,
    Evidence,
    ClaimVerdict,
    VerificationResponse,
    VerificationResult,
    HistoryItem,
    HistoryResponse,
    VerificationState,
)
from .database import Base, Verification, Claim as ClaimDB, Evidence as EvidenceDB, FactCheck

__all__ = [
    # Enums
    "ClaimType",
    "Verdict",
    "VerificationStatus",
    "EvidenceStance",
    # Request/Response schemas
    "VerifyRequest",
    "Claim",
    "SearchResult",
    "FactCheckResult",
    "Evidence",
    "ClaimVerdict",
    "VerificationResponse",
    "VerificationResult",
    "HistoryItem",
    "HistoryResponse",
    "VerificationState",
    # Database models
    "Base",
    "Verification",
    "ClaimDB",
    "EvidenceDB",
    "FactCheck",
]
