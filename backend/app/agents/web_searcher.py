"""Web Searcher Agent - Searches multiple sources for claim verification."""

import asyncio
from app.models.schemas import Claim, SearchResult, FactCheckResult
from app.tools.search import get_search_aggregator
from app.tools.factcheck import get_factcheck_api


def _build_search_queries(claim: Claim) -> list[str]:
    """
    Build multiple search queries for a claim to maximize coverage.

    Args:
        claim: The claim to search for

    Returns:
        List of search query strings
    """
    queries = []
    claim_lower = claim.text.lower()

    # Primary query: the claim itself
    queries.append(claim.text)

    # Secondary query: claim + "fact check"
    queries.append(f"{claim.text} fact check")

    # For person-related claims (alive/dead/health), add news queries
    person_keywords = ["alive", "dead", "died", "death", "health", "hospital"]
    if any(kw in claim_lower for kw in person_keywords):
        # Extract likely person name (capitalized words)
        words = claim.text.split()
        name_parts = [w for w in words if w[0].isupper() and w.lower() not in 
                      ["the", "is", "was", "has", "been", "today", "yesterday"]]
        if name_parts:
            person_name = " ".join(name_parts[:3])
            queries.append(f"{person_name} latest news today")
            queries.append(f"{person_name} 2026")  # Current year

    # For political/factual claims, add verification queries
    if any(kw in claim_lower for kw in ["president", "government", "election", "vote"]):
        queries.append(f"{claim.text} verified")

    # Tertiary: key terms from claim
    words = claim.text.split()
    if len(words) > 6:
        # Extract middle portion as key phrase
        key_phrase = " ".join(words[1:-1][:8])
        queries.append(key_phrase)

    return queries


async def search_for_claim(
    claim: Claim,
    max_results: int = 10,
    use_tavily: bool = False,
) -> tuple[list[SearchResult], list[FactCheckResult]]:
    """
    Search multiple sources for information about a claim.

    Args:
        claim: The claim to verify
        max_results: Maximum search results to return
        use_tavily: Whether to use Tavily API (limited quota)

    Returns:
        Tuple of (search_results, fact_check_results)
    """
    search_aggregator = get_search_aggregator()
    factcheck_api = get_factcheck_api()

    # Build search queries
    queries = _build_search_queries(claim)

    # Run searches in parallel
    search_tasks = []
    for query in queries[:4]:  # Use up to 4 queries for better coverage
        search_tasks.append(
            search_aggregator.search(
                query=query,
                max_results=max_results,
                use_tavily=use_tavily,
            )
        )

    # Also search Google Fact Check API
    factcheck_task = factcheck_api.check_claim(claim.text)

    # Gather all results
    results = await asyncio.gather(
        *search_tasks,
        factcheck_task,
        return_exceptions=True,
    )

    # Process search results
    all_search_results = []
    for r in results[:-1]:  # All except last (fact check)
        if isinstance(r, list):
            all_search_results.extend(r)

    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for result in all_search_results:
        if result.url not in seen_urls:
            seen_urls.add(result.url)
            unique_results.append(result)

    # Get fact check results
    fact_check_results = results[-1] if isinstance(results[-1], list) else []

    return unique_results[:max_results], fact_check_results


async def search_for_claims(
    claims: list[Claim],
    max_results_per_claim: int = 10,
    use_tavily: bool = False,
) -> tuple[dict[str, list[SearchResult]], dict[str, list[FactCheckResult]]]:
    """
    Search for multiple claims in parallel.

    Args:
        claims: List of claims to verify
        max_results_per_claim: Max results per claim
        use_tavily: Whether to use Tavily API

    Returns:
        Tuple of (search_results_by_claim_id, fact_checks_by_claim_id)
    """
    # Process claims with slight delay to avoid rate limiting
    search_results_map = {}
    fact_check_results_map = {}

    # Process in batches of 3 to avoid overwhelming APIs
    batch_size = 3
    for i in range(0, len(claims), batch_size):
        batch = claims[i:i + batch_size]

        tasks = [
            search_for_claim(claim, max_results_per_claim, use_tavily)
            for claim in batch
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for claim, result in zip(batch, results):
            if isinstance(result, tuple):
                search_results, fact_checks = result
                search_results_map[claim.id] = search_results
                fact_check_results_map[claim.id] = fact_checks
            else:
                # On error, store empty results
                search_results_map[claim.id] = []
                fact_check_results_map[claim.id] = []

        # Small delay between batches
        if i + batch_size < len(claims):
            await asyncio.sleep(0.5)

    return search_results_map, fact_check_results_map
