"""
Rate Limiter - Ethical Web Scraping

This module implements rate limiting to ensure ethical scraping:
- Per-domain rate limiting
- Configurable delays between requests
- Respect for crawl-delay from robots.txt
- Prevents server overload
"""

import time
from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class DomainState:
    """Track request state for a domain"""
    last_request: float
    request_count: int
    first_request: float


class RateLimiter:
    """
    Ethical rate limiter for web scraping

    Features:
    - Per-domain tracking
    - Configurable minimum delay
    - Automatic delay injection
    - Request counting and statistics

    Example:
        >>> limiter = RateLimiter(min_delay=1.0)
        >>> with limiter.limit("https://example.com/page1"):
        ...     response = requests.get("https://example.com/page1")
    """

    def __init__(
        self,
        min_delay: float = 1.0,
        max_concurrent_per_domain: int = 1,
        respect_crawl_delay: bool = True
    ):
        """
        Initialize RateLimiter

        Args:
            min_delay: Minimum delay between requests (seconds)
            max_concurrent_per_domain: Max concurrent requests per domain
            respect_crawl_delay: Whether to respect crawl-delay from robots.txt
        """
        self.min_delay = min_delay
        self.max_concurrent = max_concurrent_per_domain
        self.respect_crawl_delay = respect_crawl_delay

        self._domain_state: Dict[str, DomainState] = {}
        self._crawl_delays: Dict[str, float] = {}

        logger.info(
            f"RateLimiter initialized: min_delay={min_delay}s, "
            f"max_concurrent={max_concurrent_per_domain}"
        )

    def limit(self, url: str, crawl_delay: Optional[float] = None):
        """
        Context manager for rate-limited requests

        Args:
            url: URL to be requested
            crawl_delay: Optional crawl delay from robots.txt

        Example:
            >>> with limiter.limit("https://example.com/page"):
            ...     response = requests.get("https://example.com/page")
        """
        return RateLimitContext(self, url, crawl_delay)

    def wait_if_needed(self, domain: str, crawl_delay: Optional[float] = None):
        """
        Wait if needed to respect rate limits

        Args:
            domain: Domain being accessed
            crawl_delay: Optional crawl delay from robots.txt
        """
        # Get or create domain state
        if domain not in self._domain_state:
            self._domain_state[domain] = DomainState(
                last_request=0,
                request_count=0,
                first_request=time.time()
            )

        state = self._domain_state[domain]

        # Determine delay to use
        if crawl_delay is not None and self.respect_crawl_delay:
            delay = max(crawl_delay, self.min_delay)
            self._crawl_delays[domain] = crawl_delay
        elif domain in self._crawl_delays and self.respect_crawl_delay:
            delay = max(self._crawl_delays[domain], self.min_delay)
        else:
            delay = self.min_delay

        # Calculate time since last request
        if state.last_request > 0:
            elapsed = time.time() - state.last_request

            if elapsed < delay:
                wait_time = delay - elapsed
                logger.debug(f"Rate limiting {domain}: waiting {wait_time:.2f}s")
                time.sleep(wait_time)

        # Update state
        state.last_request = time.time()
        state.request_count += 1

    def set_crawl_delay(self, domain: str, delay: float):
        """
        Set crawl delay for a domain (from robots.txt)

        Args:
            domain: Domain name
            delay: Crawl delay in seconds
        """
        self._crawl_delays[domain] = delay
        logger.info(f"Set crawl delay for {domain}: {delay}s")

    def get_domain_stats(self, domain: str) -> Optional[Dict]:
        """
        Get statistics for a domain

        Args:
            domain: Domain name

        Returns:
            Dict with stats or None if domain not tracked
        """
        if domain not in self._domain_state:
            return None

        state = self._domain_state[domain]
        now = time.time()

        elapsed_since_first = now - state.first_request
        avg_rate = state.request_count / elapsed_since_first if elapsed_since_first > 0 else 0

        return {
            "domain": domain,
            "total_requests": state.request_count,
            "elapsed_seconds": elapsed_since_first,
            "avg_requests_per_second": avg_rate,
            "last_request_seconds_ago": now - state.last_request if state.last_request > 0 else None,
            "crawl_delay": self._crawl_delays.get(domain)
        }

    def get_all_stats(self) -> Dict[str, Dict]:
        """
        Get statistics for all tracked domains

        Returns:
            Dict mapping domains to their stats
        """
        return {
            domain: self.get_domain_stats(domain)
            for domain in self._domain_state.keys()
        }

    def reset_domain(self, domain: str):
        """Reset tracking for a specific domain"""
        if domain in self._domain_state:
            del self._domain_state[domain]
            logger.info(f"Reset rate limiter state for {domain}")

    def reset_all(self):
        """Reset all domain tracking"""
        self._domain_state.clear()
        self._crawl_delays.clear()
        logger.info("Reset all rate limiter state")


class RateLimitContext:
    """Context manager for rate-limited requests"""

    def __init__(self, limiter: RateLimiter, url: str, crawl_delay: Optional[float] = None):
        self.limiter = limiter
        self.url = url
        self.crawl_delay = crawl_delay
        self.domain = self._extract_domain(url)
        self.start_time = None

    def __enter__(self):
        """Wait if needed before request"""
        self.start_time = time.time()
        self.limiter.wait_if_needed(self.domain, self.crawl_delay)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Log completion"""
        if self.start_time:
            elapsed = time.time() - self.start_time
            logger.debug(f"Request to {self.domain} completed in {elapsed:.2f}s")
        return False

    @staticmethod
    def _extract_domain(url: str) -> str:
        """Extract domain from URL"""
        parsed = urlparse(url)
        return parsed.netloc


# Decorator for rate-limited functions
def rate_limited(limiter: RateLimiter):
    """
    Decorator for rate-limited functions

    Example:
        >>> limiter = RateLimiter(min_delay=1.0)
        >>> @rate_limited(limiter)
        ... def fetch_page(url):
        ...     return requests.get(url)
    """
    def decorator(func):
        def wrapper(url, *args, **kwargs):
            with limiter.limit(url):
                return func(url, *args, **kwargs)
        return wrapper
    return decorator


# Example usage and testing
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO)

    # Create rate limiter (1 request per second minimum)
    limiter = RateLimiter(min_delay=1.0)

    # Simulate requests to different domains
    print("Testing rate limiter:\n")

    urls = [
        "https://example.com/page1",
        "https://example.com/page2",
        "https://another-site.com/page1",
        "https://example.com/page3",
    ]

    for url in urls:
        start = time.time()

        with limiter.limit(url):
            # Simulate request
            print(f"Requesting: {url}")
            time.sleep(0.1)  # Simulate network delay

        elapsed = time.time() - start
        print(f"  Total time: {elapsed:.2f}s\n")

    # Show statistics
    print("\nDomain statistics:")
    for domain, stats in limiter.get_all_stats().items():
        print(f"\n{domain}:")
        print(f"  Total requests: {stats['total_requests']}")
        print(f"  Avg rate: {stats['avg_requests_per_second']:.2f} req/s")
        print(f"  Time since last: {stats['last_request_seconds_ago']:.2f}s")
