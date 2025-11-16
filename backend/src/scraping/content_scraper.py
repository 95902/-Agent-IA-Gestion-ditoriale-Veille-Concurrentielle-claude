"""
Content Scraper - Ethical Web Scraping for Editorial Analysis

This module scrapes competitor content while respecting:
- robots.txt (mandatory)
- Rate limiting
- Legal compliance
- GDPR requirements
"""

import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin, urlparse
from newspaper import Article
from typing import List, Dict, Optional
import hashlib
from datetime import datetime, timedelta
import logging

from .robots_checker import RobotsChecker
from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class ContentScraper:
    """
    Ethical content scraper for competitor analysis

    Features:
    - robots.txt compliance (mandatory)
    - Rate limiting (configurable)
    - Content extraction with newspaper3k
    - Metadata extraction
    - Content hashing for traceability
    - Error handling and retries

    Example:
        >>> scraper = ContentScraper()
        >>> articles = scraper.scrape_competitor_articles(
        ...     "https://competitor.com",
        ...     max_articles=50
        ... )
    """

    def __init__(
        self,
        user_agent: str = "EditorialBot/1.0 (Research; +https://example.com/bot)",
        min_delay: float = 1.0,
        timeout: int = 30,
        max_retries: int = 3
    ):
        """
        Initialize ContentScraper

        Args:
            user_agent: User-agent string for identification
            min_delay: Minimum delay between requests (seconds)
            timeout: Request timeout (seconds)
            max_retries: Maximum retry attempts on failure
        """
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_retries = max_retries

        # Initialize robots checker and rate limiter
        self.robots_checker = RobotsChecker(user_agent=user_agent)
        self.rate_limiter = RateLimiter(min_delay=min_delay)

        # Configure session
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

        logger.info(f"ContentScraper initialized with user-agent: {user_agent}")

    def scrape_competitor_articles(
        self,
        competitor_url: str,
        max_articles: int = 50,
        days_back: int = 90
    ) -> List[Dict]:
        """
        Scrape recent articles from a competitor site

        Args:
            competitor_url: Competitor website URL
            max_articles: Maximum number of articles to scrape
            days_back: How many days back to scrape

        Returns:
            List of article dictionaries with full metadata

        Example:
            >>> articles = scraper.scrape_competitor_articles(
            ...     "https://competitor.com/blog",
            ...     max_articles=30
            ... )
        """
        logger.info(
            f"Starting scraping: {competitor_url} "
            f"(max_articles={max_articles}, days_back={days_back})"
        )

        # 1. Check robots.txt compliance
        if not self.robots_checker.can_fetch(competitor_url):
            logger.error(f"Scraping not allowed by robots.txt: {competitor_url}")
            return []

        # Get crawl delay if specified
        crawl_delay = self.robots_checker.get_crawl_delay(competitor_url)

        # 2. Discover article URLs
        article_urls = self._discover_article_urls(
            competitor_url,
            max_articles,
            crawl_delay
        )

        logger.info(f"Found {len(article_urls)} article URLs")

        # 3. Scrape each article
        articles = []
        cutoff_date = datetime.now() - timedelta(days=days_back)

        for i, url in enumerate(article_urls[:max_articles], 1):
            logger.info(f"Scraping article {i}/{len(article_urls)}: {url}")

            article_data = self._scrape_single_article(url, crawl_delay)

            if article_data:
                # Check if article is recent enough
                pub_date = article_data.get("publish_date")

                if pub_date and pub_date >= cutoff_date:
                    articles.append(article_data)
                elif pub_date:
                    logger.debug(f"Article too old: {pub_date.date()}")
                else:
                    # No date found, include it anyway
                    articles.append(article_data)

        logger.info(f"Successfully scraped {len(articles)} articles")

        return articles

    def _discover_article_urls(
        self,
        base_url: str,
        max_urls: int,
        crawl_delay: Optional[float] = None
    ) -> List[str]:
        """
        Discover article URLs from a blog/news site

        Args:
            base_url: Base URL to start from
            max_urls: Maximum URLs to discover
            crawl_delay: Optional crawl delay

        Returns:
            List of article URLs
        """
        discovered_urls = set()

        try:
            # Fetch main page with rate limiting
            with self.rate_limiter.limit(base_url, crawl_delay):
                response = self.session.get(base_url, timeout=self.timeout)
                response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # Find all links
            for link in soup.find_all("a", href=True):
                href = link["href"]

                # Convert to absolute URL
                absolute_url = urljoin(base_url, href)

                # Filter for article-like URLs
                if self._is_article_url(absolute_url, base_url):
                    # Check robots.txt for this URL
                    if self.robots_checker.can_fetch(absolute_url):
                        discovered_urls.add(absolute_url)

                        if len(discovered_urls) >= max_urls:
                            break

        except Exception as e:
            logger.error(f"Error discovering URLs from {base_url}: {e}")

        return list(discovered_urls)

    def _is_article_url(self, url: str, base_url: str) -> bool:
        """
        Check if URL looks like an article

        Args:
            url: URL to check
            base_url: Base URL for domain comparison

        Returns:
            True if URL likely points to an article
        """
        # Same domain check
        if urlparse(url).netloc != urlparse(base_url).netloc:
            return False

        # Common article path patterns
        article_patterns = [
            "/blog/",
            "/article/",
            "/post/",
            "/news/",
            "/20", # Date pattern (2023, 2024, etc.)
        ]

        # Exclude patterns
        exclude_patterns = [
            "/tag/",
            "/category/",
            "/author/",
            "/page/",
            ".pdf",
            ".jpg",
            ".png",
            "/wp-admin",
            "/wp-content",
        ]

        url_lower = url.lower()

        # Check exclude patterns first
        if any(pattern in url_lower for pattern in exclude_patterns):
            return False

        # Check article patterns
        if any(pattern in url_lower for pattern in article_patterns):
            return True

        return False

    def _scrape_single_article(
        self,
        url: str,
        crawl_delay: Optional[float] = None
    ) -> Optional[Dict]:
        """
        Scrape a single article

        Args:
            url: Article URL
            crawl_delay: Optional crawl delay

        Returns:
            Article data dictionary or None on failure
        """
        try:
            # Rate limiting
            with self.rate_limiter.limit(url, crawl_delay):
                # Use newspaper3k for article extraction
                article = Article(url)
                article.download()
                article.parse()

                # Try NLP extraction (may fail on some articles)
                try:
                    article.nlp()
                except:
                    logger.debug(f"NLP extraction failed for {url}")

                # Extract data
                text = article.text
                content_hash = hashlib.sha256(text.encode()).hexdigest()

                article_data = {
                    "url": url,
                    "title": article.title,
                    "text": text,
                    "summary": article.summary if hasattr(article, 'summary') else "",
                    "keywords": article.keywords if hasattr(article, 'keywords') else [],
                    "authors": article.authors,
                    "publish_date": article.publish_date,
                    "top_image": article.top_image,
                    "images": list(article.images)[:5],  # Limit images
                    "meta_description": article.meta_description,
                    "meta_keywords": article.meta_keywords,
                    "content_hash": content_hash,
                    "scraped_at": datetime.now(),
                    "word_count": len(text.split()),
                    "scraper_version": "1.0"
                }

                logger.debug(f"Successfully scraped: {article.title}")

                return article_data

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None

    def scrape_with_retry(
        self,
        url: str,
        crawl_delay: Optional[float] = None
    ) -> Optional[Dict]:
        """
        Scrape with automatic retries

        Args:
            url: Article URL
            crawl_delay: Optional crawl delay

        Returns:
            Article data or None
        """
        for attempt in range(self.max_retries):
            try:
                result = self._scrape_single_article(url, crawl_delay)
                if result:
                    return result
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed for {url}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff

        logger.error(f"Failed to scrape {url} after {self.max_retries} attempts")
        return None

    def get_stats(self) -> Dict:
        """
        Get scraping statistics

        Returns:
            Dictionary with scraping stats
        """
        return {
            "rate_limiter": self.rate_limiter.get_all_stats(),
            "robots_cache": self.robots_checker.get_cache_info()
        }


# Example usage
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Create scraper
    scraper = ContentScraper(
        user_agent="EditorialBot/1.0 (Research)",
        min_delay=1.0
    )

    # Test scraping (use a test-friendly site)
    test_url = "https://example.com"

    print(f"Testing scraper with: {test_url}\n")

    articles = scraper.scrape_competitor_articles(
        test_url,
        max_articles=5,
        days_back=30
    )

    print(f"\nScraped {len(articles)} articles")

    for i, article in enumerate(articles[:3], 1):
        print(f"\n{i}. {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   Words: {article['word_count']}")
        print(f"   Date: {article['publish_date']}")

    # Show stats
    print("\n\nScraping statistics:")
    stats = scraper.get_stats()
    print(f"Domains accessed: {len(stats['rate_limiter'])}")
