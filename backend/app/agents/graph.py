"""LangGraph workflow for fake news verification."""

import uuid
from datetime import datetime
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, END

from app.config import get_settings
from app.models.schemas import (
    Claim, SearchResult, FactCheckResult, Evidence, ClaimVerdict,
    VerificationStatus, Verdict, VerificationResult
)
from app.agents.claim_extractor import extract_claims
from app.agents.web_searcher import search_for_claims
from app.agents.evidence_gatherer import gather_evidence_for_claims
from app.agents.scorer import score_claims, calculate_overall_verdict


class VerificationGraphState(TypedDict):
    """State for the verification workflow graph."""
    # Input
    verification_id: str
    input_text: str
    input_url: str | None

    # Processing state
    status: VerificationStatus
    claims: list[Claim]
    search_results: dict[str, list[SearchResult]]  # claim_id -> results
    fact_check_results: dict[str, list[FactCheckResult]]  # claim_id -> fact checks
    evidence: dict[str, list[Evidence]]  # claim_id -> evidence
    claim_verdicts: list[ClaimVerdict]

    # Output
    overall_verdict: Verdict | None
    overall_confidence: float | None
    summary: str | None

    # Control
    iteration: int
    error: str | None
    created_at: datetime
    completed_at: datetime | None


def create_initial_state(
    input_text: str,
    input_url: str | None = None,
    verification_id: str | None = None,
) -> VerificationGraphState:
    """Create initial state for verification workflow."""
    return VerificationGraphState(
        verification_id=verification_id or str(uuid.uuid4()),
        input_text=input_text,
        input_url=input_url,
        status=VerificationStatus.PENDING,
        claims=[],
        search_results={},
        fact_check_results={},
        evidence={},
        claim_verdicts=[],
        overall_verdict=None,
        overall_confidence=None,
        summary=None,
        iteration=0,
        error=None,
        created_at=datetime.utcnow(),
        completed_at=None,
    )


# ============ Node Functions ============

async def extract_claims_node(state: VerificationGraphState) -> dict:
    """Extract verifiable claims from input text."""
    settings = get_settings()

    try:
        claims = await extract_claims(
            text=state["input_text"],
            max_claims=settings.max_claims_per_request,
        )

        return {
            "claims": claims,
            "status": VerificationStatus.EXTRACTING_CLAIMS if claims else VerificationStatus.COMPLETED,
            "error": None if claims else "No verifiable claims found in the input text.",
        }

    except Exception as e:
        return {
            "claims": [],
            "status": VerificationStatus.FAILED,
            "error": f"Failed to extract claims: {str(e)}",
        }


async def search_claims_node(state: VerificationGraphState) -> dict:
    """Search for evidence to verify claims."""
    settings = get_settings()
    claims = state["claims"]

    if not claims:
        return {
            "search_results": {},
            "fact_check_results": {},
            "status": VerificationStatus.COMPLETED,
        }

    try:
        # Determine if we should use Tavily (limited quota)
        use_tavily = state["iteration"] > 0  # Use Tavily on re-search

        search_results, fact_checks = await search_for_claims(
            claims=claims,
            max_results_per_claim=settings.max_search_results_per_claim,
            use_tavily=use_tavily,
        )

        return {
            "search_results": search_results,
            "fact_check_results": fact_checks,
            "status": VerificationStatus.SEARCHING,
        }

    except Exception as e:
        return {
            "search_results": {},
            "fact_check_results": {},
            "status": VerificationStatus.FAILED,
            "error": f"Search failed: {str(e)}",
        }


async def gather_evidence_node(state: VerificationGraphState) -> dict:
    """Gather and analyze evidence from search results."""
    settings = get_settings()
    claims = state["claims"]
    search_results = state["search_results"]

    if not claims or not search_results:
        return {
            "evidence": {},
            "status": VerificationStatus.GATHERING_EVIDENCE,
        }

    try:
        evidence = await gather_evidence_for_claims(
            claims=claims,
            search_results_map=search_results,
            max_sources_per_claim=settings.max_evidence_sources_per_claim,
        )

        return {
            "evidence": evidence,
            "status": VerificationStatus.GATHERING_EVIDENCE,
        }

    except Exception as e:
        return {
            "evidence": {},
            "status": VerificationStatus.FAILED,
            "error": f"Evidence gathering failed: {str(e)}",
        }


async def score_claims_node(state: VerificationGraphState) -> dict:
    """Score claims and generate verdicts."""
    claims = state["claims"]
    evidence = state["evidence"]
    fact_checks = state["fact_check_results"]

    if not claims:
        return {
            "claim_verdicts": [],
            "overall_verdict": Verdict.UNVERIFIABLE,
            "overall_confidence": 0.0,
            "summary": "No claims to verify.",
            "status": VerificationStatus.COMPLETED,
            "completed_at": datetime.utcnow(),
        }

    try:
        # Score each claim
        claim_verdicts = await score_claims(
            claims=claims,
            evidence_map=evidence,
            fact_check_map=fact_checks,
        )

        # Calculate overall verdict
        overall_verdict, overall_confidence, summary = calculate_overall_verdict(claim_verdicts)

        return {
            "claim_verdicts": claim_verdicts,
            "overall_verdict": overall_verdict,
            "overall_confidence": overall_confidence,
            "summary": summary,
            "status": VerificationStatus.SCORING,
        }

    except Exception as e:
        return {
            "claim_verdicts": [],
            "status": VerificationStatus.FAILED,
            "error": f"Scoring failed: {str(e)}",
        }


async def finalize_node(state: VerificationGraphState) -> dict:
    """Finalize the verification process."""
    return {
        "status": VerificationStatus.COMPLETED,
        "completed_at": datetime.utcnow(),
    }


# ============ Routing Functions ============

def should_continue_after_extraction(state: VerificationGraphState) -> Literal["search", "end"]:
    """Decide whether to continue after claim extraction."""
    if state.get("error") or not state.get("claims"):
        return "end"
    return "search"


def should_re_search(state: VerificationGraphState) -> Literal["search", "finalize"]:
    """Decide whether to re-search with different queries."""
    settings = get_settings()

    # Check if we should re-search
    if state["iteration"] >= settings.max_re_search_iterations:
        return "finalize"

    # Check confidence of current verdicts
    verdicts = state.get("claim_verdicts", [])
    if not verdicts:
        return "finalize"

    avg_confidence = sum(v.confidence_score for v in verdicts) / len(verdicts)

    # Re-search if confidence is below threshold
    if avg_confidence < settings.confidence_threshold_for_re_search * 100:
        return "search"

    return "finalize"


# ============ Build the Graph ============

def create_verification_graph() -> StateGraph:
    """Create the LangGraph workflow for verification."""

    # Create the graph
    workflow = StateGraph(VerificationGraphState)

    # Add nodes
    workflow.add_node("extract_claims", extract_claims_node)
    workflow.add_node("search", search_claims_node)
    workflow.add_node("gather_evidence", gather_evidence_node)
    workflow.add_node("score", score_claims_node)
    workflow.add_node("finalize", finalize_node)

    # Set entry point
    workflow.set_entry_point("extract_claims")

    # Add edges
    workflow.add_conditional_edges(
        "extract_claims",
        should_continue_after_extraction,
        {
            "search": "search",
            "end": END,
        }
    )

    workflow.add_edge("search", "gather_evidence")
    workflow.add_edge("gather_evidence", "score")

    workflow.add_conditional_edges(
        "score",
        should_re_search,
        {
            "search": "search",
            "finalize": "finalize",
        }
    )

    workflow.add_edge("finalize", END)

    return workflow


# Compile the graph
verification_graph = create_verification_graph().compile()

# Map nodes to their output status for callback notifications
NODE_STATUS_MAP = {
    "extract_claims": VerificationStatus.EXTRACTING_CLAIMS,
    "search": VerificationStatus.SEARCHING,
    "gather_evidence": VerificationStatus.GATHERING_EVIDENCE,
    "score": VerificationStatus.SCORING,
    "finalize": VerificationStatus.COMPLETED,
}


async def run_verification(
    input_text: str,
    input_url: str | None = None,
    verification_id: str | None = None,
    on_status_change: callable = None,
) -> VerificationResult:
    """
    Run the complete verification workflow.

    Args:
        input_text: Text to verify
        input_url: Optional source URL
        verification_id: Optional pre-generated ID
        on_status_change: Optional async callback(status) called when stage changes

    Returns:
        VerificationResult with all verdicts and evidence
    """
    # Create initial state
    initial_state = create_initial_state(
        input_text=input_text,
        input_url=input_url,
        verification_id=verification_id,
    )

    # Track the final state and last notified status
    final_state = initial_state
    last_status = None

    # Run the graph with streaming to track status changes
    async for event in verification_graph.astream(initial_state, stream_mode="updates"):
        # event is a dict like {"node_name": {state_updates}}
        for node_name, updates in event.items():
            # Merge updates into final state
            final_state = {**final_state, **updates}
            
            # Notify on status change if callback provided
            if on_status_change:
                current_status = NODE_STATUS_MAP.get(node_name)
                if current_status and current_status != last_status:
                    last_status = current_status
                    try:
                        await on_status_change(current_status)
                    except Exception as e:
                        print(f"Status callback error: {e}")

    # Convert to result model
    return VerificationResult(
        id=final_state["verification_id"],
        status=final_state["status"],
        input_text=final_state["input_text"],
        input_url=final_state["input_url"],
        claims=final_state["claim_verdicts"],
        overall_verdict=final_state["overall_verdict"],
        overall_confidence=final_state["overall_confidence"],
        summary=final_state["summary"],
        created_at=final_state["created_at"],
        completed_at=final_state["completed_at"],
    )
