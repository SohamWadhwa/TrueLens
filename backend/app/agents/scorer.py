"""Scorer Agent - Calculates confidence scores and generates verdicts."""

from typing import List, Optional
from pydantic import BaseModel, Field

from app.llm.gemini import get_gemini_client
from app.models.schemas import (
    Claim, Evidence, FactCheckResult, ClaimVerdict, Verdict, EvidenceStance
)


class VerdictAnalysis(BaseModel):
    """LLM analysis for verdict determination."""
    verdict: str = Field(
        ...,
        description="Verdict: 'true', 'false', 'misleading', 'partially_true', or 'unverifiable'"
    )
    confidence_score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Confidence in the verdict (0-100)"
    )
    reasoning_factors: str = Field(
        ...,
        description="Key factors that influenced the confidence score (2-3 bullet points)"
    )
    explanation: str = Field(
        ...,
        description="Clear explanation of the verdict citing key evidence (3-5 sentences)"
    )


VERDICT_PROMPT = """You are an expert fact-checker with years of experience at major fact-checking organizations. Your task is to determine the truthfulness of a claim based on evidence.

═══════════════════════════════════════════════════════════════
CLAIM TO VERIFY:
"{claim_text}"
═══════════════════════════════════════════════════════════════

EXISTING FACT-CHECKS FROM ESTABLISHED ORGANIZATIONS:
{fact_checks_section}

EVIDENCE GATHERED FROM WEB SOURCES:
{evidence_section}

═══════════════════════════════════════════════════════════════
EVIDENCE STATISTICS:
- Total sources analyzed: {total_evidence}
- Supporting sources: {supporting_count}
- Refuting sources: {refuting_count}
- Neutral sources: {neutral_count}
- Average source credibility: {avg_credibility}%
- Highest credibility source: {highest_cred_source}
═══════════════════════════════════════════════════════════════

YOUR TASK: Provide a verdict and confidence score.

**VERDICT OPTIONS:**
- "true" - The claim is factually accurate and well-supported
- "false" - The claim is factually inaccurate, fabricated, or describes an event that did not happen
- "misleading" - Contains some truth but is presented in a deceptive or out-of-context way
- "partially_true" - Some aspects are true, others are false or unverifiable
- "unverifiable" - Cannot determine truth due to insufficient evidence (use sparingly)

**CONFIDENCE SCORING GUIDELINES:**

For TRUE claims:
- 95-100%: Universally accepted fact (e.g., historical events, scientific consensus, public deaths of famous people)
- 85-94%: Multiple credible sources confirm with no credible contradictions
- 70-84%: Credible sources support, minor uncertainties exist

For FALSE claims:
- 95-100%: Definitively disproven OR major newsworthy event with ZERO credible coverage
- 85-94%: Strong evidence contradicts OR no support for major recent claim
- 70-84%: Most evidence contradicts, some ambiguity

For MISLEADING/PARTIALLY_TRUE:
- Score based on how much of the claim is accurate (50-80% typical)

For UNVERIFIABLE:
- Use only when claim is too obscure OR evidence is genuinely contradictory
- Score should be 30-50%

**CRITICAL REASONING PRINCIPLES:**

1. **Historical/Established Facts**: Claims about well-documented events (celebrity deaths, historical events, scientific facts) should get HIGH confidence if sources confirm them. "Steve Jobs is dead" = TRUE with 95%+ confidence.

2. **Absence of Evidence for Major News**: If a claim describes a major newsworthy event (world leaders meeting, celebrity deaths, disasters) and NO credible news sources report it, this IS strong evidence it didn't happen. Rate as FALSE with high confidence (85-95%).

3. **Source Quality Matters**: Weight Reuters, AP, BBC, established newspapers higher than blogs or unknown sites. One Reuters article > five random blog posts.

4. **Recency for Current Events**: For claims about "today" or recent events, lack of coverage is more significant than for historical claims.

5. **Don't Be Overly Cautious**: If evidence clearly supports a verdict, give high confidence. Fact-checkers should be definitive when evidence warrants it.

Now analyze the claim and provide your verdict:"""


def _format_fact_checks(fact_checks: list[FactCheckResult]) -> str:
    """Format fact-check results for the prompt."""
    if not fact_checks:
        return "No existing fact-checks found for this claim."

    sections = []
    for i, fc in enumerate(fact_checks[:5], 1):
        sections.append(
            f"{i}. **{fc.publisher}** rated this claim as: **{fc.rating}**\n"
            f"   Claim reviewed: \"{fc.claim_reviewed[:200]}...\"\n"
            f"   Source: {fc.url}"
        )
    return "\n".join(sections)


def _format_evidence(evidence: list[Evidence]) -> str:
    """Format evidence for the prompt."""
    if not evidence:
        return "No evidence could be gathered for this claim."

    sections = []
    for i, ev in enumerate(evidence[:7], 1):
        stance_emoji = {
            EvidenceStance.SUPPORTING: "✓ SUPPORTS",
            EvidenceStance.REFUTING: "✗ REFUTES",
            EvidenceStance.NEUTRAL: "— NEUTRAL",
        }[ev.stance]

        sections.append(
            f"{i}. [{stance_emoji}] **{ev.title}** (Credibility: {ev.credibility_score:.0%})\n"
            f"   Source type: {ev.source_type}\n"
            f"   Summary: {ev.content_summary}\n"
            f"   URL: {ev.url}"
        )
    return "\n".join(sections)


def _is_newsworthy_claim(claim_text: str) -> tuple[bool, bool]:
    """
    Determine if a claim describes a potentially newsworthy event.
    
    Returns:
        (is_newsworthy, has_time_reference)
    """
    claim_lower = claim_text.lower()
    words = claim_text.split()
    
    # === TIME INDICATORS ===
    time_keywords = [
        "today", "yesterday", "tomorrow", "tonight", "this morning", "this evening",
        "just", "now", "recently", "breaking", "latest", "moments ago",
        "this week", "last week", "this month", "last month",
        "2024", "2025", "2026", "2027",  # Recent/current years
        "january", "february", "march", "april", "may", "june",
        "july", "august", "september", "october", "november", "december",
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    ]
    has_time_reference = any(kw in claim_lower for kw in time_keywords)
    
    # === NEWSWORTHY ACTION VERBS ===
    # Events that would definitely make news if they happened
    major_action_verbs = [
        "died", "dead", "death", "killed", "murdered", "assassinated", "executed",
        "arrested", "detained", "jailed", "imprisoned", "charged", "indicted",
        "resigned", "fired", "impeached", "ousted", "overthrown", "coup",
        "declared", "announced", "signed", "passed", "vetoed", "banned",
        "invaded", "attacked", "bombed", "launched", "struck", "destroyed",
        "met", "summit", "talks", "negotiated", "agreed", "treaty",
        "elected", "won", "lost", "defeated", "voted",
        "crashed", "explosion", "disaster", "earthquake", "hurricane", "flood",
        "discovered", "breakthrough", "cured", "invented",
        "married", "divorced", "born", "pregnant",  # For celebrities
    ]
    has_major_action = any(verb in claim_lower for verb in major_action_verbs)
    
    # === TITLES/POSITIONS (indicates important figures) ===
    titles = [
        "president", "prime minister", "minister", "secretary", "senator",
        "congressman", "congresswoman", "governor", "mayor", "chancellor",
        "king", "queen", "prince", "princess", "emperor", "pope",
        "ceo", "chairman", "director", "chief", "founder",
        "general", "admiral", "commander", "colonel",
        "ambassador", "diplomat", "envoy",
        "judge", "justice", "attorney general",
        "celebrity", "actor", "actress", "singer", "athlete", "player",
    ]
    has_important_figure = any(title in claim_lower for title in titles)
    
    # === PROPER NOUNS (capitalized words = names, places, orgs) ===
    # Count capitalized words that aren't at sentence start
    proper_nouns = []
    for i, word in enumerate(words):
        # Skip first word (sentence start) and common words
        if i > 0 and word[0].isupper() and len(word) > 1:
            clean_word = word.strip(".,!?\"'")
            if clean_word.lower() not in ["the", "a", "an", "is", "was", "has", "have", "been", "and", "or", "but", "in", "on", "at", "to", "for"]:
                proper_nouns.append(clean_word)
    
    has_multiple_proper_nouns = len(proper_nouns) >= 2  # e.g., "Person X met Person Y"
    
    # === LOCATIONS that make news ===
    news_locations = [
        "white house", "kremlin", "parliament", "congress", "senate", "capitol",
        "pentagon", "un", "united nations", "nato", "european union",
        "north korea", "iran", "russia", "china", "ukraine", "israel", "gaza", "palestine",
        "nuclear", "military", "border", "embassy", "consulate",
    ]
    has_news_location = any(loc in claim_lower for loc in news_locations)
    
    # === CALCULATE NEWSWORTHINESS ===
    # A claim is newsworthy if it has action + (important figure OR proper nouns OR location)
    is_newsworthy = has_major_action and (has_important_figure or has_multiple_proper_nouns or has_news_location)
    
    # Also newsworthy: specific recent claim about important figures even without explicit action
    if has_time_reference and has_important_figure and has_multiple_proper_nouns:
        is_newsworthy = True
    
    return is_newsworthy, has_time_reference


def _calculate_base_score(evidence: list[Evidence], fact_checks: list[FactCheckResult], claim_text: str = "") -> float:
    """
    Calculate a base confidence score from evidence statistics.
    
    - For newsworthy events with no supporting evidence, high confidence in FALSE verdict.
    - For well-supported claims with credible sources, high confidence in TRUE verdict.
    """
    # Analyze if this is a newsworthy claim
    is_newsworthy, has_time_reference = _is_newsworthy_claim(claim_text)
    
    # Count supporting vs refuting/neutral
    supporting = sum(1 for e in evidence if e.stance == EvidenceStance.SUPPORTING)
    refuting = sum(1 for e in evidence if e.stance == EvidenceStance.REFUTING)
    
    # Calculate average credibility of evidence
    avg_credibility = 0.0
    if evidence:
        avg_credibility = sum(e.credibility_score for e in evidence) / len(evidence)
    
    # === HIGH CONFIDENCE TRUE: Well-supported claims ===
    # Multiple credible sources agree with no refutation = very confident it's true
    if supporting >= 3 and refuting == 0:
        if avg_credibility >= 0.8:
            return 95.0  # Very high - multiple highly credible sources agree
        elif avg_credibility >= 0.7:
            return 92.0  # High - credible sources agree
        else:
            return 88.0  # Good support from decent sources
    
    if supporting >= 2 and refuting == 0 and avg_credibility >= 0.75:
        return 90.0  # Two+ credible sources, no refutation
    
    if supporting >= 1 and refuting == 0 and avg_credibility >= 0.85:
        return 88.0  # At least one highly credible source (Reuters, AP, etc.)
    
    # Fact-checkers confirm = very high confidence
    if fact_checks and supporting > 0:
        return 92.0  # Fact-checkers + supporting evidence
    
    # === HIGH CONFIDENCE FALSE: Newsworthy but unsupported ===
    # For newsworthy recent events with NO supporting evidence - this is significant
    # If a major event happened, credible news sources would report it
    if is_newsworthy and has_time_reference and supporting == 0:
        # No credible source supports a newsworthy recent event claim
        # Absence of coverage IS evidence it didn't happen
        if fact_checks:
            return 90.0  # Very high confidence it's false
        elif len(evidence) > 0 and refuting > 0:
            return 88.0  # High confidence with refuting evidence
        elif len(evidence) > 0:
            return 85.0  # High confidence - neutral evidence but no support
        else:
            return 80.0  # Still high - newsworthy event would have coverage
    
    # Newsworthy but no time reference - still significant if no support
    if is_newsworthy and supporting == 0 and len(evidence) > 2:
        return 75.0  # Moderately high - major claim with no support
    
    if not evidence and not fact_checks:
        return 20.0  # Very low confidence if no evidence

    # === STANDARD SCORING for mixed/unclear evidence ===
    score = 30.0  # Base score

    # Factor 1: Existing fact-checks (high weight)
    if fact_checks:
        score += min(len(fact_checks) * 15, 30)  # Up to 30 points

    # Factor 2: Evidence quantity
    score += min(len(evidence) * 5, 20)  # Up to 20 points

    # Factor 3: Source credibility
    if evidence:
        score += avg_credibility * 20  # Up to 20 points (increased from 15)

    # Factor 4: Evidence agreement
    if evidence:
        if supporting + refuting > 0:
            # More agreement = higher confidence
            agreement_ratio = max(supporting, refuting) / (supporting + refuting)
            score += agreement_ratio * 15  # Up to 15 points (increased from 10)

    return min(score, 95.0)  # Cap at 95


async def score_claim(
    claim: Claim,
    evidence: list[Evidence],
    fact_checks: list[FactCheckResult],
) -> ClaimVerdict:
    """
    Score a claim and generate a verdict.

    Args:
        claim: The claim to score
        evidence: Gathered evidence
        fact_checks: Existing fact-check results

    Returns:
        ClaimVerdict with verdict, score, and explanation
    """
    client = get_gemini_client()

    # Calculate evidence statistics for the LLM
    supporting_count = sum(1 for e in evidence if e.stance == EvidenceStance.SUPPORTING)
    refuting_count = sum(1 for e in evidence if e.stance == EvidenceStance.REFUTING)
    neutral_count = sum(1 for e in evidence if e.stance == EvidenceStance.NEUTRAL)
    
    avg_credibility = 0
    highest_cred_source = "N/A"
    if evidence:
        avg_credibility = int(sum(e.credibility_score for e in evidence) / len(evidence) * 100)
        highest_cred = max(evidence, key=lambda e: e.credibility_score)
        highest_cred_source = f"{highest_cred.title} ({highest_cred.credibility_score:.0%})"

    # Format prompt with all statistics
    prompt = VERDICT_PROMPT.format(
        claim_text=claim.text,
        fact_checks_section=_format_fact_checks(fact_checks),
        evidence_section=_format_evidence(evidence),
        total_evidence=len(evidence),
        supporting_count=supporting_count,
        refuting_count=refuting_count,
        neutral_count=neutral_count,
        avg_credibility=avg_credibility,
        highest_cred_source=highest_cred_source,
    )

    try:
        # Get LLM analysis - the LLM is now the primary scorer
        analysis = await client.generate_structured(
            prompt=prompt,
            output_schema=VerdictAnalysis,
            system_prompt="You are a senior fact-checker. Be confident and definitive when evidence supports a clear verdict. Don't hedge unnecessarily.",
        )

        # Parse verdict
        verdict = Verdict.UNVERIFIABLE
        verdict_lower = analysis.verdict.lower().replace("_", "")
        if "true" == verdict_lower:
            verdict = Verdict.TRUE
        elif "false" == verdict_lower:
            verdict = Verdict.FALSE
        elif "misleading" in verdict_lower:
            verdict = Verdict.MISLEADING
        elif "partial" in verdict_lower:
            verdict = Verdict.PARTIALLY_TRUE

        # LLM is primary scorer, apply minor adjustments based on evidence strength
        llm_score = analysis.confidence_score
        
        # Adjustment: Boost if LLM and evidence align strongly
        if verdict == Verdict.TRUE and supporting_count >= 2 and refuting_count == 0:
            llm_score = max(llm_score, 85)  # Floor at 85% for well-supported true claims
        elif verdict == Verdict.FALSE and refuting_count >= 2 and supporting_count == 0:
            llm_score = max(llm_score, 85)  # Floor at 85% for well-refuted false claims
        elif verdict == Verdict.FALSE and supporting_count == 0 and len(evidence) >= 3:
            # Major claim with no support
            llm_score = max(llm_score, 80)
            
        # Cap adjustment
        final_score = min(llm_score, 98)  # Never quite 100%

        return ClaimVerdict(
            claim_id=claim.id,
            claim_text=claim.text,
            verdict=verdict,
            confidence_score=round(final_score, 1),
            explanation=analysis.explanation,
            evidence=evidence,
            fact_checks=fact_checks,
        )

    except Exception as e:
        print(f"Error scoring claim: {e}")
        # Fallback verdict
        return ClaimVerdict(
            claim_id=claim.id,
            claim_text=claim.text,
            verdict=Verdict.UNVERIFIABLE,
            confidence_score=0.0,
            explanation=f"Unable to verify this claim due to an error: {str(e)}",
            evidence=evidence,
            fact_checks=fact_checks,
        )


async def score_claims(
    claims: list[Claim],
    evidence_map: dict[str, list[Evidence]],
    fact_check_map: dict[str, list[FactCheckResult]],
) -> list[ClaimVerdict]:
    """
    Score multiple claims.

    Args:
        claims: List of claims
        evidence_map: Evidence by claim ID
        fact_check_map: Fact-checks by claim ID

    Returns:
        List of ClaimVerdict objects
    """
    verdicts = []

    for claim in claims:
        evidence = evidence_map.get(claim.id, [])
        fact_checks = fact_check_map.get(claim.id, [])

        verdict = await score_claim(claim, evidence, fact_checks)
        verdicts.append(verdict)

    return verdicts


def calculate_overall_verdict(claim_verdicts: list[ClaimVerdict]) -> tuple[Verdict, float, str]:
    """
    Calculate overall verdict from individual claim verdicts.

    Returns:
        Tuple of (overall_verdict, overall_confidence, summary)
    """
    if not claim_verdicts:
        return Verdict.UNVERIFIABLE, 0.0, "No claims could be extracted or verified."

    # Count verdicts
    verdict_counts = {v: 0 for v in Verdict}
    total_confidence = 0.0

    for cv in claim_verdicts:
        verdict_counts[cv.verdict] += 1
        total_confidence += cv.confidence_score

    avg_confidence = total_confidence / len(claim_verdicts)

    # Determine overall verdict
    # Priority: FALSE > MISLEADING > PARTIALLY_TRUE > UNVERIFIABLE > TRUE
    if verdict_counts[Verdict.FALSE] > 0:
        if verdict_counts[Verdict.FALSE] >= len(claim_verdicts) / 2:
            overall = Verdict.FALSE
        else:
            overall = Verdict.MISLEADING
    elif verdict_counts[Verdict.MISLEADING] > 0:
        overall = Verdict.MISLEADING
    elif verdict_counts[Verdict.PARTIALLY_TRUE] > 0:
        overall = Verdict.PARTIALLY_TRUE
    elif verdict_counts[Verdict.UNVERIFIABLE] > len(claim_verdicts) / 2:
        overall = Verdict.UNVERIFIABLE
    else:
        overall = Verdict.TRUE

    # Generate summary
    summary_parts = []
    total = len(claim_verdicts)

    if verdict_counts[Verdict.TRUE] > 0:
        summary_parts.append(f"{verdict_counts[Verdict.TRUE]}/{total} claims verified as true")
    if verdict_counts[Verdict.FALSE] > 0:
        summary_parts.append(f"{verdict_counts[Verdict.FALSE]}/{total} claims found false")
    if verdict_counts[Verdict.MISLEADING] > 0:
        summary_parts.append(f"{verdict_counts[Verdict.MISLEADING]}/{total} claims are misleading")
    if verdict_counts[Verdict.PARTIALLY_TRUE] > 0:
        summary_parts.append(f"{verdict_counts[Verdict.PARTIALLY_TRUE]}/{total} claims partially true")
    if verdict_counts[Verdict.UNVERIFIABLE] > 0:
        summary_parts.append(f"{verdict_counts[Verdict.UNVERIFIABLE]}/{total} claims unverifiable")

    summary = ". ".join(summary_parts) + f". Average confidence: {avg_confidence:.0f}%."

    return overall, avg_confidence, summary
