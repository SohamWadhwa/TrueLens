"""Evidence Gatherer Agent - Scrapes and analyzes evidence from search results."""

import uuid
from typing import List
from pydantic import BaseModel, Field

from app.llm.gemini import get_gemini_client
from app.models.schemas import Claim, SearchResult, Evidence, EvidenceStance
from app.tools.scraper import get_scraper


class EvidenceAnalysis(BaseModel):
    """Analysis of a single piece of evidence."""
    stance: str = Field(
        ...,
        description="Evidence stance: 'supporting', 'refuting', or 'neutral'"
    )
    summary: str = Field(
        ...,
        description="Brief summary of how this evidence relates to the claim (2-3 sentences)"
    )
    relevance_score: float = Field(
        ...,
        ge=0,
        le=1,
        description="How relevant this evidence is to the claim (0-1)"
    )


EVIDENCE_ANALYSIS_PROMPT = """You are an expert fact-checker analyzing evidence for a claim.

CLAIM TO VERIFY:
"{claim_text}"

SOURCE INFORMATION:
- URL: {url}
- Title: {title}
- Source Type: {source_type}
- Credibility Score: {credibility_score}

CONTENT FROM SOURCE:
---
{content}
---

Analyze this content and determine:
1. **Stance**: Does this evidence SUPPORT the claim, REFUTE it, or is it NEUTRAL/unrelated?
2. **Summary**: Briefly explain how this evidence relates to the claim (2-3 sentences)
3. **Relevance**: How relevant is this evidence to verifying the claim? (0.0 to 1.0)

Consider:
- Does the content directly address the claim?
- Is there factual information that confirms or contradicts the claim?
- Is the source reliable for this type of claim?

Be objective and base your analysis only on the evidence provided."""


async def analyze_evidence(
    claim: Claim,
    scraped_content: dict,
) -> Evidence | None:
    """
    Analyze scraped content as evidence for a claim.

    Args:
        claim: The claim being verified
        scraped_content: Dict with url, title, content, credibility_score, source_type

    Returns:
        Evidence object or None if analysis fails
    """
    client = get_gemini_client()

    # Truncate content if too long
    content = scraped_content.get("content", "")[:5000]

    if not content or len(content) < 50:
        return None

    prompt = EVIDENCE_ANALYSIS_PROMPT.format(
        claim_text=claim.text,
        url=scraped_content.get("url", ""),
        title=scraped_content.get("title", "Unknown"),
        source_type=scraped_content.get("source_type", "unknown"),
        credibility_score=scraped_content.get("credibility_score", 0.5),
        content=content,
    )

    try:
        analysis = await client.generate_structured(
            prompt=prompt,
            output_schema=EvidenceAnalysis,
            system_prompt="You are an objective fact-checker. Analyze evidence fairly.",
        )

        # Convert stance string to enum
        stance = EvidenceStance.NEUTRAL
        stance_lower = analysis.stance.lower()
        if "support" in stance_lower:
            stance = EvidenceStance.SUPPORTING
        elif "refut" in stance_lower:
            stance = EvidenceStance.REFUTING

        # Only include evidence with meaningful relevance
        if analysis.relevance_score < 0.15:
            return None

        return Evidence(
            id=str(uuid.uuid4()),
            claim_id=claim.id,
            url=scraped_content.get("url", ""),
            title=scraped_content.get("title", "Unknown"),
            content_summary=analysis.summary,
            stance=stance,
            credibility_score=scraped_content.get("credibility_score", 0.5),
            source_type=scraped_content.get("source_type", "unknown"),
        )

    except Exception as e:
        print(f"Error analyzing evidence: {e}")
        return None


async def gather_evidence(
    claim: Claim,
    search_results: list[SearchResult],
    max_sources: int = 5,
) -> list[Evidence]:
    """
    Gather and analyze evidence for a claim from search results.

    Args:
        claim: The claim to verify
        search_results: Search results to scrape
        max_sources: Maximum number of sources to scrape

    Returns:
        List of Evidence objects
    """
    scraper = get_scraper()

    # Get URLs to scrape (prioritize diverse sources)
    urls = [r.url for r in search_results[:max_sources * 2]]  # Get extra in case some fail

    # Scrape content
    scraped_contents = await scraper.scrape_multiple(urls, max_concurrent=5)

    # Analyze each piece of content
    evidence_list = []
    for content in scraped_contents[:max_sources]:
        evidence = await analyze_evidence(claim, content)
        if evidence:
            evidence_list.append(evidence)

    # Sort by credibility score
    evidence_list.sort(key=lambda e: e.credibility_score, reverse=True)

    return evidence_list


async def gather_evidence_for_claims(
    claims: list[Claim],
    search_results_map: dict[str, list[SearchResult]],
    max_sources_per_claim: int = 5,
) -> dict[str, list[Evidence]]:
    """
    Gather evidence for multiple claims.

    Args:
        claims: List of claims
        search_results_map: Search results by claim ID
        max_sources_per_claim: Max sources to scrape per claim

    Returns:
        Dict mapping claim_id to list of Evidence
    """
    evidence_map = {}

    for claim in claims:
        search_results = search_results_map.get(claim.id, [])
        if search_results:
            evidence = await gather_evidence(claim, search_results, max_sources_per_claim)
            evidence_map[claim.id] = evidence
        else:
            evidence_map[claim.id] = []

    return evidence_map
