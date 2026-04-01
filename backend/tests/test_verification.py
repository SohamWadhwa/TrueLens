"""Tests for the verification workflow."""

import pytest
from app.models.schemas import Claim, ClaimType, Verdict, EvidenceStance


def test_claim_model():
    """Test Claim model creation."""
    claim = Claim(
        id="test-123",
        text="The Earth is round",
        original_context="Scientists confirm that the Earth is round.",
        claim_type=ClaimType.SCIENTIFIC,
    )
    assert claim.id == "test-123"
    assert claim.claim_type == ClaimType.SCIENTIFIC


def test_verdict_enum():
    """Test Verdict enum values."""
    assert Verdict.TRUE.value == "true"
    assert Verdict.FALSE.value == "false"
    assert Verdict.MISLEADING.value == "misleading"


def test_evidence_stance_enum():
    """Test EvidenceStance enum values."""
    assert EvidenceStance.SUPPORTING.value == "supporting"
    assert EvidenceStance.REFUTING.value == "refuting"
    assert EvidenceStance.NEUTRAL.value == "neutral"


# Integration tests would require API keys
# @pytest.mark.asyncio
# async def test_claim_extraction():
#     from app.agents.claim_extractor import extract_claims
#     text = "The population of Earth is approximately 8 billion people."
#     claims = await extract_claims(text)
#     assert len(claims) > 0
