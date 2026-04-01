"""Test configuration."""

import pytest


@pytest.fixture
def sample_text():
    """Sample text for testing."""
    return """
    According to a recent study, eating chocolate every day can extend your life by 10 years.
    The research was conducted by scientists at Harvard University and published in Nature journal.
    Dr. John Smith, the lead researcher, stated that "chocolate contains powerful antioxidants."
    """


@pytest.fixture
def sample_claim():
    """Sample claim for testing."""
    from app.models.schemas import Claim, ClaimType
    return Claim(
        id="test-claim-1",
        text="Eating chocolate every day can extend your life by 10 years",
        original_context="According to a recent study, eating chocolate every day can extend your life by 10 years.",
        claim_type=ClaimType.SCIENTIFIC,
    )
