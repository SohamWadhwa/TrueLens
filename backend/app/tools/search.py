"""Web search tools: DuckDuckGo, Tavily."""

import asyncio
import warnings
from typing import Optional
import httpx

# Suppress the package rename warning
with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message=".*has been renamed.*")
    from duckduckgo_search import DDGS

from app.config import get_settings
from app.models.schemas import SearchResult


class DuckDuckGoSearch:
    """DuckDuckGo search tool (free, unlimited)."""

    def __init__(self):
        self.ddgs = DDGS()

    async def search(
        self,
        query: str,
        max_results: int = 10,
        region: str = "wt-wt",
        time_filter: Optional[str] = None,  # d=day, w=week, m=month, y=year
    ) -> list[SearchResult]:
        """Search DuckDuckGo for query."""
        try:
            # Run sync DDGS in thread pool
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: list(
                    self.ddgs.text(
                        query,
                        region=region,
                        safesearch="moderate",
                        timelimit=time_filter,
                        max_results=max_results,
                    )
                ),
            )

            return [
                SearchResult(
                    url=r.get("href", ""),
                    title=r.get("title", ""),
                    snippet=r.get("body", ""),
                    source=self._extract_domain(r.get("href", "")),
                )
                for r in results
                if r.get("href")
            ]
        except Exception as e:
            print(f"DuckDuckGo search error: {e}")
            return []

    async def search_news(
        self,
        query: str,
        max_results: int = 10,
        time_filter: Optional[str] = "m",  # Default to last month for news
    ) -> list[SearchResult]:
        """Search DuckDuckGo News."""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: list(
                    self.ddgs.news(
                        query,
                        safesearch="moderate",
                        timelimit=time_filter,
                        max_results=max_results,
                    )
                ),
            )

            return [
                SearchResult(
                    url=r.get("url", ""),
                    title=r.get("title", ""),
                    snippet=r.get("body", ""),
                    source=r.get("source", ""),
                    published_date=r.get("date"),
                )
                for r in results
                if r.get("url")
            ]
        except Exception as e:
            print(f"DuckDuckGo news search error: {e}")
            return []

    @staticmethod
    def _extract_domain(url: str) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.replace("www.", "")
        except Exception:
            return ""


class TavilySearch:
    """Tavily AI search tool (1000 free requests/month)."""

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.tavily_api_key
        self.base_url = "https://api.tavily.com"

    async def search(
        self,
        query: str,
        max_results: int = 5,
        search_depth: str = "basic",  # or "advanced"
        include_answer: bool = True,
    ) -> list[SearchResult]:
        """Search using Tavily API."""
        if not self.api_key:
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/search",
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "search_depth": search_depth,
                        "include_answer": include_answer,
                        "max_results": max_results,
                    },
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for r in data.get("results", []):
                    results.append(
                        SearchResult(
                            url=r.get("url", ""),
                            title=r.get("title", ""),
                            snippet=r.get("content", ""),
                            source=self._extract_domain(r.get("url", "")),
                            published_date=r.get("published_date"),
                        )
                    )
                return results

        except Exception as e:
            print(f"Tavily search error: {e}")
            return []

    @staticmethod
    def _extract_domain(url: str) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc.replace("www.", "")
        except Exception:
            return ""


class SearchAggregator:
    """Aggregates results from multiple search providers."""

    def __init__(self):
        self.duckduckgo = DuckDuckGoSearch()
        self.tavily = TavilySearch()

    async def search(
        self,
        query: str,
        max_results: int = 10,
        use_tavily: bool = False,  # Only use if DDG returns few results
    ) -> list[SearchResult]:
        """
        Search using DuckDuckGo primarily, with Tavily as enhancement.

        Args:
            query: Search query
            max_results: Maximum results to return
            use_tavily: Whether to include Tavily results

        Returns:
            Deduplicated list of search results
        """
        # Start with DuckDuckGo (free, unlimited)
        ddg_results = await self.duckduckgo.search(query, max_results=max_results)
        ddg_news = await self.duckduckgo.search_news(query, max_results=max_results // 2)

        all_results = ddg_results + ddg_news

        # Use Tavily if requested and DDG returned few results
        if use_tavily and len(all_results) < max_results // 2:
            tavily_results = await self.tavily.search(query, max_results=max_results // 2)
            all_results.extend(tavily_results)

        # Deduplicate by URL
        seen_urls = set()
        unique_results = []
        for result in all_results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)

        return unique_results[:max_results]


# Global instances
_search_aggregator: SearchAggregator | None = None


def get_search_aggregator() -> SearchAggregator:
    """Get or create search aggregator instance."""
    global _search_aggregator
    if _search_aggregator is None:
        _search_aggregator = SearchAggregator()
    return _search_aggregator
