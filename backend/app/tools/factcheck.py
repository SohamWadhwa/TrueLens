"""Google Fact Check Tools API integration."""

import httpx
from typing import Optional

from app.config import get_settings
from app.models.schemas import FactCheckResult


class GoogleFactCheckAPI:
    """Google Fact Check Tools API client (10,000 free requests/day)."""

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.google_factcheck_api_key
        self.base_url = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

    async def search(
        self,
        query: str,
        language_code: str = "en",
        max_results: int = 10,
    ) -> list[FactCheckResult]:
        """
        Search for existing fact-checks related to the query.

        Args:
            query: Claim text to search for
            language_code: Language code (default: en)
            max_results: Maximum results to return

        Returns:
            List of fact-check results from various publishers
        """
        if not self.api_key:
            # Return empty if no API key configured
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    self.base_url,
                    params={
                        "key": self.api_key,
                        "query": query,
                        "languageCode": language_code,
                        "pageSize": max_results,
                    },
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for claim in data.get("claims", []):
                    # Each claim may have multiple reviews
                    for review in claim.get("claimReview", []):
                        results.append(
                            FactCheckResult(
                                claim_reviewed=claim.get("text", ""),
                                rating=review.get("textualRating", "Unknown"),
                                publisher=review.get("publisher", {}).get("name", "Unknown"),
                                url=review.get("url", ""),
                            )
                        )

                return results[:max_results]

        except httpx.HTTPStatusError as e:
            print(f"Google Fact Check API HTTP error: {e}")
            return []
        except Exception as e:
            print(f"Google Fact Check API error: {e}")
            return []

    async def check_claim(self, claim_text: str) -> list[FactCheckResult]:
        """
        Check if a specific claim has been fact-checked.

        Searches for both the exact claim and key terms.
        """
        # Search for the full claim
        results = await self.search(claim_text)

        # If few results, try searching for key phrases
        if len(results) < 3:
            # Extract key terms (simple approach - first 10 words)
            words = claim_text.split()[:10]
            if len(words) > 3:
                key_phrase = " ".join(words)
                additional_results = await self.search(key_phrase)

                # Deduplicate by URL
                seen_urls = {r.url for r in results}
                for r in additional_results:
                    if r.url not in seen_urls:
                        results.append(r)
                        seen_urls.add(r.url)

        return results


# Global instance
_factcheck_api: GoogleFactCheckAPI | None = None


def get_factcheck_api() -> GoogleFactCheckAPI:
    """Get or create Fact Check API instance."""
    global _factcheck_api
    if _factcheck_api is None:
        _factcheck_api = GoogleFactCheckAPI()
    return _factcheck_api
