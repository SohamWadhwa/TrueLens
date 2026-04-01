"""Pydantic schemas for request/response models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ClaimType(str, Enum):
    """Type of claim extracted from text."""
    STATISTICAL = "statistical"
    EVENT = "event"
    QUOTE = "quote"
    SCIENTIFIC = "scientific"
    PREDICTION = "prediction"
    CONSPIRACY = "conspiracy"
    GENERAL = "general"


class Verdict(str, Enum):
    """Verification verdict for a claim."""
    TRUE = "true"
    FALSE = "false"
    MISLEADING = "misleading"
    UNVERIFIABLE = "unverifiable"
    PARTIALLY_TRUE = "partially_true"


class VerificationStatus(str, Enum):
    """Status of verification process."""
    PENDING = "pending"
    EXTRACTING_CLAIMS = "extracting_claims"
    SEARCHING = "searching"
    GATHERING_EVIDENCE = "gathering_evidence"
    SCORING = "scoring"
    COMPLETED = "completed"
    FAILED = "failed"


class EvidenceStance(str, Enum):
    """Stance of evidence relative to the claim."""
    SUPPORTING = "supporting"
    REFUTING = "refuting"
    NEUTRAL = "neutral"


# ============ Request Models ============

class VerifyRequest(BaseModel):
    """Request to verify text for fake news."""
    text: str = Field(..., min_length=10, max_length=50000, description="Text to verify")
    url: Optional[str] = Field(None, description="Optional URL source of the text")


# ============ Core Domain Models ============

class Claim(BaseModel):
    """A verifiable claim extracted from text."""
    id: str = Field(..., description="Unique claim identifier")
    text: str = Field(..., description="The claim text")
    original_context: str = Field(..., description="Surrounding context from original text")
    claim_type: ClaimType = Field(default=ClaimType.GENERAL, description="Type of claim")


class SearchResult(BaseModel):
    """A search result from web search."""
    url: str = Field(..., description="URL of the result")
    title: str = Field(..., description="Title of the page")
    snippet: str = Field(..., description="Text snippet from the result")
    source: str = Field(default="", description="Source/domain name")
    published_date: Optional[str] = Field(None, description="Publication date if available")


class FactCheckResult(BaseModel):
    """Result from fact-check API."""
    claim_reviewed: str = Field(..., description="The claim that was reviewed")
    rating: str = Field(..., description="The fact-check rating")
    publisher: str = Field(..., description="Publisher of the fact-check")
    url: str = Field(..., description="URL to the fact-check article")


class Evidence(BaseModel):
    """Evidence gathered for a claim."""
    id: str = Field(..., description="Unique evidence identifier")
    claim_id: str = Field(..., description="ID of the claim this evidence relates to")
    url: str = Field(..., description="Source URL")
    title: str = Field(..., description="Source title")
    content_summary: str = Field(..., description="Summary of relevant content")
    stance: EvidenceStance = Field(..., description="Evidence stance relative to claim")
    credibility_score: float = Field(..., ge=0, le=1, description="Source credibility score")
    source_type: str = Field(default="unknown", description="Type of source (news, blog, academic)")


class ClaimVerdict(BaseModel):
    """Verdict for a single claim."""
    claim_id: str = Field(..., description="ID of the claim")
    claim_text: str = Field(..., description="Text of the claim")
    verdict: Verdict = Field(..., description="Verification verdict")
    confidence_score: float = Field(..., ge=0, le=100, description="Confidence score 0-100")
    explanation: str = Field(..., description="Human-readable explanation")
    evidence: list[Evidence] = Field(default_factory=list, description="Supporting evidence")
    fact_checks: list[FactCheckResult] = Field(default_factory=list, description="Existing fact-checks")


# ============ Response Models ============

class VerificationResponse(BaseModel):
    """Response for verification request."""
    id: str = Field(..., description="Verification ID")
    status: VerificationStatus = Field(..., description="Current status")
    created_at: datetime = Field(..., description="Timestamp of creation")
    message: Optional[str] = Field(None, description="Status message")


class VerificationResult(BaseModel):
    """Complete verification result."""
    id: str = Field(..., description="Verification ID")
    status: VerificationStatus = Field(..., description="Current status")
    input_text: str = Field(..., description="Original input text")
    input_url: Optional[str] = Field(None, description="Source URL if provided")
    claims: list[ClaimVerdict] = Field(default_factory=list, description="Verified claims")
    overall_verdict: Optional[Verdict] = Field(None, description="Overall verdict")
    overall_confidence: Optional[float] = Field(None, description="Overall confidence score")
    summary: Optional[str] = Field(None, description="Summary explanation")
    created_at: datetime = Field(..., description="Timestamp of creation")
    completed_at: Optional[datetime] = Field(None, description="Timestamp of completion")


class HistoryItem(BaseModel):
    """Item in verification history."""
    id: str
    input_preview: str = Field(..., description="Preview of input text (first 100 chars)")
    overall_verdict: Optional[Verdict]
    overall_confidence: Optional[float]
    claims_count: int
    created_at: datetime
    completed_at: Optional[datetime]


class HistoryResponse(BaseModel):
    """Response for history endpoint."""
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int


# ============ LangGraph State Models ============

class VerificationState(BaseModel):
    """State for LangGraph verification workflow."""
    verification_id: str
    input_text: str
    input_url: Optional[str] = None
    claims: list[Claim] = Field(default_factory=list)
    search_results: dict[str, list[SearchResult]] = Field(default_factory=dict)  # claim_id -> results
    fact_check_results: dict[str, list[FactCheckResult]] = Field(default_factory=dict)
    evidence: dict[str, list[Evidence]] = Field(default_factory=dict)  # claim_id -> evidence
    claim_verdicts: list[ClaimVerdict] = Field(default_factory=list)
    iteration: int = 0
    status: VerificationStatus = VerificationStatus.PENDING
    error: Optional[str] = None
