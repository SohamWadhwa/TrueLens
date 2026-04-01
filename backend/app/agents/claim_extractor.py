"""Claim Extractor Agent - Extracts verifiable claims from text."""

import uuid
from typing import List
from pydantic import BaseModel, Field

from app.llm.gemini import get_gemini_client
from app.models.schemas import Claim, ClaimType


class ExtractedClaim(BaseModel):
    """Single extracted claim."""
    text: str = Field(..., description="The verifiable claim statement")
    original_context: str = Field(..., description="The surrounding context from the original text")
    claim_type: str = Field(
        default="general",
        description="Type of claim: statistical, event, quote, scientific, or general"
    )


class ExtractedClaimsResponse(BaseModel):
    """Response containing all extracted claims."""
    claims: List[ExtractedClaim] = Field(default_factory=list)


CLAIM_EXTRACTION_PROMPT = """You are an expert fact-checker tasked with extracting verifiable claims from text.

Analyze the following text and extract ALL claims that can be fact-checked. Focus on:
1. **Statistical claims**: Numbers, percentages, rankings, quantities
2. **Event claims**: Things that allegedly happened or will happen at specific times/places
3. **Quote attributions**: Statements attributed to specific people
4. **Scientific claims**: Claims about research, studies, health, science
5. **Predictions/Prophecies**: Claims about future events (these CAN be fact-checked for credibility)
6. **Conspiracy theories**: Claims about hidden events, cover-ups, secret agendas
7. **General factual claims**: Other verifiable statements of fact

IMPORTANT RULES:
- Extract claims even if they seem obviously false - that's what fact-checking is for!
- Predictions and prophecies SHOULD be extracted (e.g., "world will end in X" - these are fact-checkable as misinformation)
- Each claim should be a complete, standalone statement
- Preserve the original wording as much as possible
- Include enough context to understand the claim
- Exclude PURE opinions with no factual component (e.g., "I like pizza")
- Exclude vague statements with nothing specific to verify

EXAMPLES OF CLAIMS TO EXTRACT:
- "The world will end in 2026" → YES, extract (can be checked as misinformation)
- "Vaccines cause autism" → YES, extract (can be fact-checked)
- "Elvis is still alive" → YES, extract (can be verified)
- "I think the weather is nice" → NO, pure opinion

TEXT TO ANALYZE:
---
{text}
---

Extract all fact-checkable claims from this text. If the text contains only a single claim or statement, extract that one claim. For each claim, provide:
1. The claim text (exact or slightly rephrased for clarity)
2. The original context (sentence or paragraph containing the claim)
3. The claim type (statistical, event, quote, scientific, prediction, conspiracy, or general)

You MUST extract at least one claim if the text contains any checkable statement. Only return empty if the text is truly just greetings or pure opinion with zero factual content."""


async def extract_claims(text: str, max_claims: int = 10) -> list[Claim]:
    """
    Extract verifiable claims from input text.

    Args:
        text: Input text to analyze
        max_claims: Maximum number of claims to extract

    Returns:
        List of Claim objects
    """
    client = get_gemini_client()

    # Format prompt with input text
    prompt = CLAIM_EXTRACTION_PROMPT.format(text=text[:15000])  # Limit input size

    try:
        # Get structured response from Gemini
        response = await client.generate_structured(
            prompt=prompt,
            output_schema=ExtractedClaimsResponse,
            system_prompt="You are an expert fact-checker. Extract only verifiable factual claims.",
        )

        # Convert to Claim objects with generated IDs
        claims = []
        for i, extracted in enumerate(response.claims[:max_claims]):
            claim_type = ClaimType.GENERAL
            try:
                claim_type = ClaimType(extracted.claim_type.lower())
            except ValueError:
                pass

            claims.append(
                Claim(
                    id=str(uuid.uuid4()),
                    text=extracted.text,
                    original_context=extracted.original_context,
                    claim_type=claim_type,
                )
            )

        return claims

    except Exception as e:
        print(f"Error extracting claims: {e}")
        # Fallback: treat entire text as a single claim if short enough
        if len(text) < 500:
            return [
                Claim(
                    id=str(uuid.uuid4()),
                    text=text,
                    original_context=text,
                    claim_type=ClaimType.GENERAL,
                )
            ]
        return []
