"""
Robots.txt Checker - Legal Compliance Module

This module ensures ethical and legal web scraping by:
- Checking robots.txt before any scraping
- Respecting disallow rules
- Caching robots.txt to avoid repeated requests
- CRITICAL: This is mandatory for legal compliance
"""

import urllib.robotparser
from urllib.parse import urlparse, urljoin
from typing import Optional, Dict
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RobotsCache:
    """Cache entry for robots.txt"""
    parser: urllib.robotparser.RobotFileParser
    fetched_at: datetime
    url: str


class RobotsChecker:
    """
    Checks robots.txt compliance for ethical web scraping

    Features:
    - Automatic robots.txt fetching
    - Cache with TTL (default 24 hours)
    - User-agent specific rules
    - Crawl-delay respect

    Example:
        >>> checker = RobotsChecker(user_agent="MyBot/1.0")
        >>> if checker.can_fetch("https://example.com/blog/article"):
        ...     # Scraping is allowed
        ...     scrape_page()
    """

    def __init__(
        self,
        user_agent: str = "EditorialBot/1.0",
        cache_ttl_hours: int = 24
    ):
        """
        Initialize RobotsChecker

        Args:
            user_agent: User-agent string for identification
            cache_ttl_hours: How long to cache robots.txt (hours)
        """
        self.user_agent = user_agent
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self._cache: Dict[str, RobotsCache] = {}

        logger.info(f"RobotsChecker initialized with user-agent: {user_agent}")

    def can_fetch(self, url: str) -> bool:
        """
        Check if URL can be fetched according to robots.txt

        Args:
            url: Target URL to check

        Returns:
            True if fetching is allowed, False otherwise

        Note:
            If robots.txt cannot be fetched or parsed, returns False
            (fail-safe approach for legal compliance)
        """
        try:
            # Get base URL for robots.txt
            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"

            # Get or fetch robots.txt
            parser = self._get_parser(base_url)

            if parser is None:
                logger.warning(f"Cannot fetch robots.txt for {base_url}, denying access")
                return False

            # Check if allowed
            allowed = parser.can_fetch(self.user_agent, url)

            if not allowed:
                logger.info(f"Access denied by robots.txt: {url}")

            return allowed

        except Exception as e:
            logger.error(f"Error checking robots.txt for {url}: {e}")
            # Fail-safe: deny access on error
            return False

    def get_crawl_delay(self, url: str) -> Optional[float]:
        """
        Get crawl delay from robots.txt if specified

        Args:
            url: Target URL

        Returns:
            Crawl delay in seconds, or None if not specified
        """
        try:
            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"

            parser = self._get_parser(base_url)

            if parser is None:
                return None

            # Get crawl delay for our user-agent
            delay = parser.crawl_delay(self.user_agent)

            if delay:
                logger.info(f"Crawl delay for {base_url}: {delay}s")

            return delay

        except Exception as e:
            logger.error(f"Error getting crawl delay for {url}: {e}")
            return None

    def _get_parser(self, base_url: str) -> Optional[urllib.robotparser.RobotFileParser]:
        """
        Get robots.txt parser, from cache or by fetching

        Args:
            base_url: Base URL (e.g., "https://example.com")

        Returns:
            RobotFileParser instance or None on error
        """
        # Check cache
        if base_url in self._cache:
            cache_entry = self._cache[base_url]

            # Check if cache is still valid
            if datetime.now() - cache_entry.fetched_at < self.cache_ttl:
                logger.debug(f"Using cached robots.txt for {base_url}")
                return cache_entry.parser
            else:
                logger.debug(f"Cache expired for {base_url}, refetching")

        # Fetch new robots.txt
        return self._fetch_robots(base_url)

    def _fetch_robots(self, base_url: str) -> Optional[urllib.robotparser.RobotFileParser]:
        """
        Fetch and parse robots.txt

        Args:
            base_url: Base URL

        Returns:
            RobotFileParser or None on error
        """
        try:
            robots_url = urljoin(base_url, "/robots.txt")

            logger.info(f"Fetching robots.txt from {robots_url}")

            # Create parser
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(robots_url)

            # Fetch and parse
            parser.read()

            # Cache result
            self._cache[base_url] = RobotsCache(
                parser=parser,
                fetched_at=datetime.now(),
                url=robots_url
            )

            logger.info(f"Successfully fetched and cached robots.txt for {base_url}")

            return parser

        except Exception as e:
            logger.error(f"Failed to fetch robots.txt from {base_url}: {e}")
            return None

    def clear_cache(self):
        """Clear robots.txt cache"""
        self._cache.clear()
        logger.info("Robots.txt cache cleared")

    def get_cache_info(self) -> Dict[str, dict]:
        """
        Get information about cached robots.txt entries

        Returns:
            Dict mapping base URLs to cache info
        """
        return {
            url: {
                "fetched_at": entry.fetched_at.isoformat(),
                "age_hours": (datetime.now() - entry.fetched_at).total_seconds() / 3600,
                "robots_url": entry.url
            }
            for url, entry in self._cache.items()
        }


# Example usage and testing
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO)

    # Test with real websites
    checker = RobotsChecker(user_agent="EditorialBot/1.0 (Research)")

    # Test URLs
    test_urls = [
        "https://example.com/blog",
        "https://www.wikipedia.org/wiki/Python",
        "https://github.com/trending",
    ]

    print("Testing robots.txt checker:\n")

    for url in test_urls:
        allowed = checker.can_fetch(url)
        delay = checker.get_crawl_delay(url)

        print(f"URL: {url}")
        print(f"  Allowed: {allowed}")
        print(f"  Crawl delay: {delay}s" if delay else "  Crawl delay: Not specified")
        print()

    # Show cache
    print("\nCache info:")
    for url, info in checker.get_cache_info().items():
        print(f"{url}: fetched {info['age_hours']:.2f}h ago")
