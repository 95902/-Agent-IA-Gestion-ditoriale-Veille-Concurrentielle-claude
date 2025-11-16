"""
Trend Detector - Detect trending topics and emerging themes

Analyzes temporal patterns in content to identify:
- Emerging topics
- Growing keywords
- Topic momentum
- Content patterns
"""

from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import logging

logger = logging.getLogger(__name__)


class TrendDetector:
    """
    Detects trends in content over time

    Features:
    - Temporal keyword analysis
    - Topic momentum calculation
    - Trend classification (emerging, growing, declining)
    - Time-based comparisons

    Example:
        >>> detector = TrendDetector()
        >>> trends = detector.detect_trends(articles, time_window_days=30)
    """

    def __init__(self, keyword_analyzer=None):
        """
        Initialize TrendDetector

        Args:
            keyword_analyzer: Optional KeywordAnalyzer instance
        """
        self.keyword_analyzer = keyword_analyzer
        logger.info("TrendDetector initialized")

    def detect_trends(
        self,
        articles: List[Dict],
        time_window_days: int = 30,
        min_mentions: int = 3,
        min_growth_pct: float = 20.0
    ) -> List[Dict]:
        """
        Detect trending topics from articles

        Args:
            articles: List of articles with 'publish_date' and 'text'/'keywords'
            time_window_days: Window for "recent" period (days)
            min_mentions: Minimum mentions to consider
            min_growth_pct: Minimum growth percentage to flag as trending

        Returns:
            List of trend dictionaries sorted by growth
        """
        logger.info(
            f"Detecting trends: window={time_window_days}d, "
            f"min_mentions={min_mentions}, min_growth={min_growth_pct}%"
        )

        # Split articles into recent and older periods
        cutoff_date = datetime.now() - timedelta(days=time_window_days)
        older_cutoff = cutoff_date - timedelta(days=time_window_days)

        recent_articles = []
        older_articles = []

        for article in articles:
            pub_date = article.get("publish_date")

            if not pub_date:
                continue

            if isinstance(pub_date, str):
                try:
                    pub_date = datetime.fromisoformat(pub_date)
                except:
                    continue

            if pub_date >= cutoff_date:
                recent_articles.append(article)
            elif pub_date >= older_cutoff:
                older_articles.append(article)

        logger.info(
            f"Split articles: {len(recent_articles)} recent, "
            f"{len(older_articles)} older"
        )

        if not recent_articles:
            logger.warning("No recent articles found")
            return []

        # Extract keywords from both periods
        recent_keywords = self._extract_all_keywords(recent_articles)
        older_keywords = self._extract_all_keywords(older_articles)

        # Calculate trends
        trends = []

        for keyword, recent_count in recent_keywords.items():
            if recent_count < min_mentions:
                continue

            older_count = older_keywords.get(keyword, 0)

            # Calculate growth
            if older_count > 0:
                growth_pct = ((recent_count - older_count) / older_count) * 100
            else:
                growth_pct = 100.0  # New topic

            # Calculate momentum (acceleration)
            momentum = self._calculate_momentum(
                keyword,
                recent_articles,
                time_window_days
            )

            # Classify trend
            trend_type = self._classify_trend(growth_pct, momentum)

            if growth_pct >= min_growth_pct or trend_type == "emerging":
                trends.append({
                    "keyword": keyword,
                    "recent_count": recent_count,
                    "older_count": older_count,
                    "growth_pct": round(growth_pct, 1),
                    "momentum": round(momentum, 2),
                    "trend_type": trend_type,
                    "first_seen": self._get_first_seen(keyword, articles)
                })

        # Sort by growth percentage
        trends.sort(key=lambda x: x["growth_pct"], reverse=True)

        logger.info(f"Detected {len(trends)} trending topics")

        return trends

    def detect_emerging_topics(
        self,
        articles: List[Dict],
        lookback_days: int = 90,
        emergence_window_days: int = 14
    ) -> List[Dict]:
        """
        Detect newly emerging topics (topics that recently appeared)

        Args:
            articles: List of articles
            lookback_days: How far back to look
            emergence_window_days: Recent window for "emerging"

        Returns:
            List of emerging topic dictionaries
        """
        cutoff_date = datetime.now() - timedelta(days=lookback_days)
        recent_cutoff = datetime.now() - timedelta(days=emergence_window_days)

        # Get all keywords with dates
        keyword_dates = defaultdict(list)

        for article in articles:
            pub_date = article.get("publish_date")
            if not pub_date or pub_date < cutoff_date:
                continue

            keywords = self._get_article_keywords(article)
            for keyword in keywords:
                keyword_dates[keyword].append(pub_date)

        # Find emerging topics
        emerging = []

        for keyword, dates in keyword_dates.items():
            # Check if most mentions are recent
            recent_dates = [d for d in dates if d >= recent_cutoff]

            if len(recent_dates) >= 3:  # At least 3 recent mentions
                recency_ratio = len(recent_dates) / len(dates)

                if recency_ratio >= 0.7:  # 70%+ of mentions are recent
                    emerging.append({
                        "keyword": keyword,
                        "total_mentions": len(dates),
                        "recent_mentions": len(recent_dates),
                        "recency_ratio": round(recency_ratio, 2),
                        "first_mention": min(dates).isoformat(),
                        "latest_mention": max(dates).isoformat()
                    })

        # Sort by recency ratio
        emerging.sort(key=lambda x: x["recency_ratio"], reverse=True)

        return emerging

    def analyze_topic_lifecycle(
        self,
        keyword: str,
        articles: List[Dict],
        bucket_days: int = 7
    ) -> Dict:
        """
        Analyze lifecycle of a specific topic

        Args:
            keyword: Keyword/topic to analyze
            articles: List of articles
            bucket_days: Days per bucket for timeline

        Returns:
            Lifecycle analysis dictionary
        """
        # Collect mentions over time
        mentions_by_date = defaultdict(int)

        for article in articles:
            pub_date = article.get("publish_date")
            if not pub_date:
                continue

            keywords = self._get_article_keywords(article)

            if keyword.lower() in [k.lower() for k in keywords]:
                # Bucket by week
                bucket = pub_date.date()
                mentions_by_date[bucket] += 1

        if not mentions_by_date:
            return {"keyword": keyword, "status": "not_found"}

        # Create timeline
        sorted_dates = sorted(mentions_by_date.keys())
        timeline = [
            {"date": str(date), "mentions": mentions_by_date[date]}
            for date in sorted_dates
        ]

        # Calculate statistics
        total_mentions = sum(mentions_by_date.values())
        peak_date = max(mentions_by_date.items(), key=lambda x: x[1])

        # Determine lifecycle stage
        recent_mentions = sum(
            count for date, count in mentions_by_date.items()
            if date >= (datetime.now().date() - timedelta(days=30))
        )

        if recent_mentions > total_mentions * 0.5:
            stage = "growing"
        elif recent_mentions > total_mentions * 0.2:
            stage = "mature"
        else:
            stage = "declining"

        return {
            "keyword": keyword,
            "total_mentions": total_mentions,
            "first_seen": str(sorted_dates[0]),
            "last_seen": str(sorted_dates[-1]),
            "peak_date": str(peak_date[0]),
            "peak_mentions": peak_date[1],
            "stage": stage,
            "timeline": timeline
        }

    def compare_periods(
        self,
        articles: List[Dict],
        period1_days: int = 30,
        period2_days: int = 30
    ) -> Dict:
        """
        Compare two time periods for trend analysis

        Args:
            articles: List of articles
            period1_days: Recent period (days)
            period2_days: Comparison period (days)

        Returns:
            Comparison statistics
        """
        now = datetime.now()
        period1_start = now - timedelta(days=period1_days)
        period2_start = period1_start - timedelta(days=period2_days)
        period2_end = period1_start

        # Split articles
        period1_articles = []
        period2_articles = []

        for article in articles:
            pub_date = article.get("publish_date")
            if not pub_date:
                continue

            if pub_date >= period1_start:
                period1_articles.append(article)
            elif period2_start <= pub_date < period2_end:
                period2_articles.append(article)

        # Extract keywords
        period1_keywords = self._extract_all_keywords(period1_articles)
        period2_keywords = self._extract_all_keywords(period2_articles)

        # Find new, growing, declining keywords
        new_keywords = set(period1_keywords.keys()) - set(period2_keywords.keys())
        disappeared_keywords = set(period2_keywords.keys()) - set(period1_keywords.keys())

        growing = []
        declining = []

        for keyword in set(period1_keywords.keys()) & set(period2_keywords.keys()):
            p1_count = period1_keywords[keyword]
            p2_count = period2_keywords[keyword]

            change_pct = ((p1_count - p2_count) / p2_count) * 100

            if change_pct > 20:
                growing.append((keyword, change_pct))
            elif change_pct < -20:
                declining.append((keyword, change_pct))

        return {
            "period1": {
                "days": period1_days,
                "articles": len(period1_articles),
                "unique_keywords": len(period1_keywords)
            },
            "period2": {
                "days": period2_days,
                "articles": len(period2_articles),
                "unique_keywords": len(period2_keywords)
            },
            "new_keywords": list(new_keywords)[:10],
            "disappeared_keywords": list(disappeared_keywords)[:10],
            "growing_keywords": sorted(growing, key=lambda x: x[1], reverse=True)[:10],
            "declining_keywords": sorted(declining, key=lambda x: x[1])[:10]
        }

    def _extract_all_keywords(self, articles: List[Dict]) -> Dict[str, int]:
        """Extract and count all keywords from articles"""
        all_keywords = []

        for article in articles:
            keywords = self._get_article_keywords(article)
            all_keywords.extend([k.lower() for k in keywords])

        return dict(Counter(all_keywords))

    def _get_article_keywords(self, article: Dict) -> List[str]:
        """Get keywords from article (from metadata or text)"""
        keywords = []

        # From metadata
        if "keywords" in article:
            keywords.extend(article["keywords"])

        # From title
        if "title" in article:
            # Simple: extract words from title
            title_words = article["title"].split()
            keywords.extend([w for w in title_words if len(w) > 4])

        return keywords

    def _calculate_momentum(
        self,
        keyword: str,
        recent_articles: List[Dict],
        time_window_days: int
    ) -> float:
        """
        Calculate keyword momentum (acceleration)

        Returns positive if accelerating, negative if decelerating
        """
        # Split recent period in half
        mid_point_days = time_window_days // 2
        cutoff = datetime.now() - timedelta(days=mid_point_days)

        first_half_count = 0
        second_half_count = 0

        for article in recent_articles:
            pub_date = article.get("publish_date")
            if not pub_date:
                continue

            keywords = self._get_article_keywords(article)

            if keyword.lower() in [k.lower() for k in keywords]:
                if pub_date >= cutoff:
                    second_half_count += 1
                else:
                    first_half_count += 1

        # Calculate momentum
        if first_half_count == 0:
            return 1.0 if second_half_count > 0 else 0.0

        momentum = (second_half_count - first_half_count) / first_half_count

        return momentum

    def _classify_trend(self, growth_pct: float, momentum: float) -> str:
        """Classify trend type"""
        if growth_pct >= 100 and momentum > 0.5:
            return "emerging"
        elif growth_pct >= 50:
            return "growing"
        elif growth_pct >= 20:
            return "rising"
        elif growth_pct <= -20:
            return "declining"
        else:
            return "stable"

    def _get_first_seen(self, keyword: str, articles: List[Dict]) -> str:
        """Get date when keyword was first seen"""
        first_date = None

        for article in articles:
            pub_date = article.get("publish_date")
            if not pub_date:
                continue

            keywords = self._get_article_keywords(article)

            if keyword.lower() in [k.lower() for k in keywords]:
                if first_date is None or pub_date < first_date:
                    first_date = pub_date

        return first_date.isoformat() if first_date else "unknown"


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Sample articles with dates
    articles = [
        {
            "title": "AI transforms business",
            "keywords": ["AI", "business", "transformation"],
            "publish_date": datetime.now() - timedelta(days=5)
        },
        {
            "title": "ChatGPT usage grows",
            "keywords": ["ChatGPT", "AI", "growth"],
            "publish_date": datetime.now() - timedelta(days=3)
        },
        {
            "title": "Machine learning advances",
            "keywords": ["machine learning", "AI", "technology"],
            "publish_date": datetime.now() - timedelta(days=40)
        },
        {
            "title": "ChatGPT in education",
            "keywords": ["ChatGPT", "education", "AI"],
            "publish_date": datetime.now() - timedelta(days=2)
        },
    ]

    detector = TrendDetector()

    print("=== TREND DETECTION ===\n")
    trends = detector.detect_trends(articles, time_window_days=30)

    for trend in trends:
        print(f"{trend['keyword']}: {trend['growth_pct']}% growth ({trend['trend_type']})")
        print(f"  Recent: {trend['recent_count']}, Older: {trend['older_count']}")
        print(f"  Momentum: {trend['momentum']}\n")

    print("=== EMERGING TOPICS ===\n")
    emerging = detector.detect_emerging_topics(articles)

    for topic in emerging:
        print(f"{topic['keyword']}: {topic['recency_ratio']*100:.0f}% recent")
        print(f"  Mentions: {topic['recent_mentions']}/{topic['total_mentions']}\n")
