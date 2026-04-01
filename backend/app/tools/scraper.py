"""Web scraper for extracting content from URLs."""

import asyncio
import re
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup


# Known credible news domains - comprehensive list
CREDIBLE_NEWS_DOMAINS = {
    # === Wire Services (Highest credibility) ===
    "reuters.com": 0.95,
    "apnews.com": 0.95,
    "afp.com": 0.95,
    "upi.com": 0.90,
    
    # === Fact-Checkers (Highest credibility) ===
    "factcheck.org": 0.95,
    "snopes.com": 0.92,
    "politifact.com": 0.92,
    "fullfact.org": 0.92,
    "leadstories.com": 0.90,
    "checkyourfact.com": 0.88,
    "truthorfiction.com": 0.88,
    "africacheck.org": 0.90,
    "altnews.in": 0.88,
    "boomlive.in": 0.88,
    "vishvasnews.com": 0.85,
    
    # === International News - Quality Tier ===
    "bbc.com": 0.90,
    "bbc.co.uk": 0.90,
    "theguardian.com": 0.85,
    "telegraph.co.uk": 0.82,
    "independent.co.uk": 0.80,
    "ft.com": 0.88,  # Financial Times
    "economist.com": 0.88,
    "aljazeera.com": 0.82,
    "dw.com": 0.85,  # Deutsche Welle
    "france24.com": 0.85,
    "abc.net.au": 0.85,  # Australian Broadcasting
    "cbc.ca": 0.85,  # Canadian Broadcasting
    "scmp.com": 0.80,  # South China Morning Post
    "japantimes.co.jp": 0.80,
    "hindustantimes.com": 0.75,
    "thehindu.com": 0.78,
    "indianexpress.com": 0.78,
    "ndtv.com": 0.75,
    
    # === US Major News ===
    "nytimes.com": 0.85,
    "washingtonpost.com": 0.85,
    "wsj.com": 0.85,
    "npr.org": 0.85,
    "pbs.org": 0.85,
    "cnn.com": 0.75,
    "foxnews.com": 0.70,
    "msnbc.com": 0.72,
    "nbcnews.com": 0.80,
    "cbsnews.com": 0.80,
    "abcnews.go.com": 0.80,
    "usatoday.com": 0.75,
    "politico.com": 0.82,
    "thehill.com": 0.78,
    "axios.com": 0.80,
    "vox.com": 0.75,
    "theatlantic.com": 0.82,
    "newyorker.com": 0.82,
    "slate.com": 0.72,
    "huffpost.com": 0.68,
    "buzzfeednews.com": 0.70,
    "vice.com": 0.68,
    "thedailybeast.com": 0.70,
    
    # === Business/Finance News ===
    "bloomberg.com": 0.85,
    "forbes.com": 0.75,
    "businessinsider.com": 0.72,
    "cnbc.com": 0.78,
    "marketwatch.com": 0.75,
    "fortune.com": 0.78,
    "barrons.com": 0.82,
    
    # === Tech News ===
    "techcrunch.com": 0.75,
    "theverge.com": 0.75,
    "arstechnica.com": 0.78,
    "wired.com": 0.78,
    "cnet.com": 0.72,
    "engadget.com": 0.70,
    
    # === Science/Health (Very High credibility) ===
    "nature.com": 0.95,
    "sciencemag.org": 0.95,
    "science.org": 0.95,
    "scientificamerican.com": 0.90,
    "newscientist.com": 0.85,
    "livescience.com": 0.75,
    "sciencedaily.com": 0.80,
    "medscape.com": 0.85,
    "webmd.com": 0.75,
    "mayoclinic.org": 0.90,
    "healthline.com": 0.72,
    
    # === Government (High credibility for official info) ===
    "whitehouse.gov": 0.90,
    "state.gov": 0.90,
    "congress.gov": 0.92,
    "cdc.gov": 0.95,
    "nih.gov": 0.95,
    "fda.gov": 0.92,
    "epa.gov": 0.90,
    "nasa.gov": 0.95,
    "fbi.gov": 0.90,
    "justice.gov": 0.90,
    "treasury.gov": 0.90,
    "gov.uk": 0.90,
    "canada.ca": 0.88,
    "australia.gov.au": 0.88,
    
    # === International Organizations ===
    "who.int": 0.95,
    "un.org": 0.90,
    "worldbank.org": 0.88,
    "imf.org": 0.88,
    "europa.eu": 0.88,
    "nato.int": 0.85,
    
    # === Magazines/General Interest ===
    "time.com": 0.80,
    "newsweek.com": 0.72,
    "people.com": 0.65,
    "rollingstone.com": 0.70,
    "vanityfair.com": 0.72,
    
    # === Reference ===
    "wikipedia.org": 0.70,  # Good for background, not primary source
    "britannica.com": 0.85,
    "merriam-webster.com": 0.88,
    
    # === Sports ===
    "espn.com": 0.80,
    "sports.yahoo.com": 0.75,
    "bleacherreport.com": 0.70,
    "theathletic.com": 0.80,
}

# Academic/research domains
ACADEMIC_DOMAINS = {
    ".edu": 0.85,
    ".ac.uk": 0.85,
    ".ac.in": 0.82,
    ".edu.au": 0.85,
    "arxiv.org": 0.82,
    "scholar.google.com": 0.78,
    "researchgate.net": 0.72,
    "pubmed.ncbi.nlm.nih.gov": 0.92,
    "jstor.org": 0.88,
    "ssrn.com": 0.80,
    "springer.com": 0.85,
    "wiley.com": 0.85,
    "elsevier.com": 0.85,
    "ieee.org": 0.88,
    "acm.org": 0.88,
}


class WebScraper:
    """Async web scraper for content extraction."""

    def __init__(self, timeout: float = 15.0, max_content_length: int = 10000):
        self.timeout = timeout
        self.max_content_length = max_content_length
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def scrape_url(self, url: str) -> Optional[dict]:
        """
        Scrape content from a URL.

        Returns:
            Dict with 'title', 'content', 'published_date', 'credibility_score'
            or None if scraping fails
        """
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                headers=self.headers,
                verify=False,  # Disable SSL verification to avoid certificate issues
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                # Check content type
                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type.lower():
                    return None

                html = response.text
                soup = BeautifulSoup(html, "html.parser")

                # Extract title
                title = self._extract_title(soup)

                # Extract main content
                content = self._extract_content(soup)

                # Extract publication date
                published_date = self._extract_date(soup)

                # Calculate credibility score
                credibility = self._calculate_credibility(url)

                # Determine source type
                source_type = self._determine_source_type(url)

                return {
                    "url": url,
                    "title": title,
                    "content": content[:self.max_content_length],
                    "published_date": published_date,
                    "credibility_score": credibility,
                    "source_type": source_type,
                }

        except httpx.TimeoutException:
            print(f"Timeout scraping {url}")
            return None
        except httpx.HTTPStatusError as e:
            print(f"HTTP error scraping {url}: {e.response.status_code}")
            return None
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return None

    async def scrape_multiple(
        self,
        urls: list[str],
        max_concurrent: int = 5
    ) -> list[dict]:
        """Scrape multiple URLs concurrently."""
        semaphore = asyncio.Semaphore(max_concurrent)

        async def scrape_with_semaphore(url: str) -> Optional[dict]:
            async with semaphore:
                return await self.scrape_url(url)

        tasks = [scrape_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return [r for r in results if isinstance(r, dict)]

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        # Try og:title first
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"]

        # Try title tag
        title_tag = soup.find("title")
        if title_tag and title_tag.string:
            return title_tag.string.strip()

        # Try h1
        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)

        return "Unknown Title"

    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main article content."""
        # Remove unwanted elements
        for element in soup.find_all(["script", "style", "nav", "header", "footer", "aside", "ad", "iframe"]):
            element.decompose()

        # Try article tag first
        article = soup.find("article")
        if article:
            return self._clean_text(article.get_text(separator=" ", strip=True))

        # Try main tag
        main = soup.find("main")
        if main:
            return self._clean_text(main.get_text(separator=" ", strip=True))

        # Try common content class names
        for class_name in ["content", "article-body", "post-content", "entry-content", "story-body"]:
            content_div = soup.find(class_=re.compile(class_name, re.I))
            if content_div:
                return self._clean_text(content_div.get_text(separator=" ", strip=True))

        # Fallback: get all paragraph text
        paragraphs = soup.find_all("p")
        text = " ".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 50)
        return self._clean_text(text)

    def _extract_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract publication date."""
        # Try various meta tags
        date_meta_names = [
            ("property", "article:published_time"),
            ("name", "pubdate"),
            ("name", "publishdate"),
            ("name", "date"),
            ("itemprop", "datePublished"),
        ]

        for attr, value in date_meta_names:
            meta = soup.find("meta", {attr: value})
            if meta and meta.get("content"):
                return meta["content"][:10]  # Return just the date part

        # Try time tag
        time_tag = soup.find("time", datetime=True)
        if time_tag:
            return time_tag["datetime"][:10]

        return None

    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove common boilerplate phrases
        boilerplate = [
            r"Subscribe to our newsletter",
            r"Sign up for our",
            r"Click here to",
            r"Share this article",
            r"Follow us on",
            r"Advertisement",
            r"Sponsored content",
        ]
        for pattern in boilerplate:
            text = re.sub(pattern, "", text, flags=re.I)
        return text.strip()

    def _calculate_credibility(self, url: str) -> float:
        """Calculate source credibility score based on domain."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower().replace("www.", "")

            # Check exact domain match
            if domain in CREDIBLE_NEWS_DOMAINS:
                return CREDIBLE_NEWS_DOMAINS[domain]

            # Check academic domains
            for suffix, score in ACADEMIC_DOMAINS.items():
                if domain.endswith(suffix):
                    return score

            # Government domains
            if domain.endswith(".gov") or domain.endswith(".gov.uk"):
                return 0.90

            # Default score for unknown sources
            return 0.50

        except Exception:
            return 0.50

    def _determine_source_type(self, url: str) -> str:
        """Determine the type of source."""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower().replace("www.", "")

            if domain in CREDIBLE_NEWS_DOMAINS:
                if any(fc in domain for fc in ["factcheck", "snopes", "politifact", "fullfact"]):
                    return "fact_checker"
                return "news"

            for suffix in ACADEMIC_DOMAINS:
                if domain.endswith(suffix):
                    return "academic"

            if domain.endswith(".gov") or domain.endswith(".gov.uk"):
                return "government"

            if "blog" in domain or "medium.com" in domain or "substack" in domain:
                return "blog"

            if any(social in domain for social in ["twitter", "facebook", "reddit", "youtube"]):
                return "social_media"

            return "unknown"

        except Exception:
            return "unknown"


# Global instance
_scraper: WebScraper | None = None


def get_scraper() -> WebScraper:
    """Get or create scraper instance."""
    global _scraper
    if _scraper is None:
        _scraper = WebScraper()
    return _scraper
