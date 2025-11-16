"""
Competitor Analyzer - Comprehensive competitor content analysis

Analyzes competitor content to extract:
- Content patterns
- Publishing strategies
- Topic coverage
- Performance metrics
- Gaps and opportunities
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import logging
import statistics

logger = logging.getLogger(__name__)


class CompetitorAnalyzer:
    """
    Analyzes competitor content for strategic insights

    Provides:
    - Publication frequency analysis
    - Content format analysis
    - Topic coverage analysis
    - Engagement estimation
    - Gap identification

    Example:
        >>> analyzer = CompetitorAnalyzer()
        >>> insights = analyzer.analyze_competitor(articles)
    """

    def __init__(self, nlp_components: Optional[Dict] = None):
        """
        Initialize CompetitorAnalyzer

        Args:
            nlp_components: Dict with 'keyword_analyzer', 'embeddings', etc.
        """
        self.nlp_components = nlp_components or {}
        logger.info("CompetitorAnalyzer initialized")

    def analyze_competitor(
        self,
        articles: List[Dict],
        competitor_name: str = "Competitor"
    ) -> Dict:
        """
        Complete analysis of a competitor's content

        Args:
            articles: List of competitor articles
            competitor_name: Name of competitor

        Returns:
            Comprehensive analysis dictionary
        """
        logger.info(f"Analyzing competitor: {competitor_name} ({len(articles)} articles)")

        if not articles:
            return self._empty_analysis(competitor_name)

        analysis = {
            "competitor_name": competitor_name,
            "total_articles": len(articles),
            "analysis_date": datetime.now().isoformat(),
            "publication_metrics": self.analyze_publication_frequency(articles),
            "content_metrics": self.analyze_content_metrics(articles),
            "topic_coverage": self.analyze_topic_coverage(articles),
            "format_distribution": self.analyze_format_distribution(articles),
            "keyword_analysis": self.analyze_keywords(articles),
            "temporal_patterns": self.analyze_temporal_patterns(articles),
            "content_quality": self.estimate_content_quality(articles)
        }

        logger.info(f"Analysis complete for {competitor_name}")

        return analysis

    def analyze_publication_frequency(self, articles: List[Dict]) -> Dict:
        """
        Analyze publication frequency and patterns

        Returns:
        - Articles per week/month
        - Publication trend
        - Consistency score
        - Peak publication days
        """
        # Filter articles with dates
        dated_articles = [
            a for a in articles
            if a.get("publish_date") is not None
        ]

        if not dated_articles:
            return {
                "weekly_avg": 0,
                "monthly_avg": 0,
                "trend": "unknown",
                "consistency": 0
            }

        # Sort by date
        dated_articles.sort(key=lambda x: x["publish_date"])

        # Calculate time span
        first_date = dated_articles[0]["publish_date"]
        last_date = dated_articles[-1]["publish_date"]

        if isinstance(first_date, str):
            first_date = datetime.fromisoformat(first_date)
        if isinstance(last_date, str):
            last_date = datetime.fromisoformat(last_date)

        time_span_days = (last_date - first_date).days or 1

        # Calculate frequencies
        weekly_avg = (len(dated_articles) / time_span_days) * 7
        monthly_avg = (len(dated_articles) / time_span_days) * 30

        # Detect trend (recent vs older)
        mid_date = first_date + (last_date - first_date) / 2
        recent = sum(1 for a in dated_articles if a["publish_date"] >= mid_date)
        older = len(dated_articles) - recent

        if recent > older * 1.2:
            trend = "increasing"
        elif recent < older * 0.8:
            trend = "decreasing"
        else:
            trend = "stable"

        # Calculate consistency (standard deviation of intervals)
        intervals = []
        for i in range(1, len(dated_articles)):
            interval = (dated_articles[i]["publish_date"] - dated_articles[i-1]["publish_date"]).days
            intervals.append(interval)

        if intervals:
            avg_interval = statistics.mean(intervals)
            std_interval = statistics.stdev(intervals) if len(intervals) > 1 else 0
            consistency = max(0, 1 - (std_interval / avg_interval)) if avg_interval > 0 else 0
        else:
            consistency = 0

        # Publication day patterns
        day_counts = Counter()
        for article in dated_articles:
            pub_date = article["publish_date"]
            if isinstance(pub_date, str):
                pub_date = datetime.fromisoformat(pub_date)
            day_name = pub_date.strftime("%A")
            day_counts[day_name] += 1

        return {
            "weekly_avg": round(weekly_avg, 1),
            "monthly_avg": round(monthly_avg, 1),
            "trend": trend,
            "consistency_score": round(consistency, 2),
            "time_span_days": time_span_days,
            "peak_days": day_counts.most_common(3),
            "first_article": first_date.isoformat(),
            "last_article": last_date.isoformat()
        }

    def analyze_content_metrics(self, articles: List[Dict]) -> Dict:
        """
        Analyze content characteristics

        Returns:
        - Average word count
        - Length distribution
        - Readability estimates
        """
        word_counts = []
        image_counts = []

        for article in articles:
            # Word count
            text = article.get("text", "")
            word_count = len(text.split())
            word_counts.append(word_count)

            # Image count
            images = article.get("images", [])
            image_counts.append(len(images))

        if not word_counts:
            return {}

        return {
            "avg_word_count": int(statistics.mean(word_counts)),
            "median_word_count": int(statistics.median(word_counts)),
            "min_word_count": min(word_counts),
            "max_word_count": max(word_counts),
            "std_word_count": int(statistics.stdev(word_counts)) if len(word_counts) > 1 else 0,
            "avg_images": round(statistics.mean(image_counts), 1) if image_counts else 0,
            "length_distribution": self._categorize_lengths(word_counts)
        }

    def analyze_topic_coverage(self, articles: List[Dict], top_n: int = 10) -> Dict:
        """
        Analyze topics covered by competitor

        Returns:
        - Most covered topics
        - Topic diversity
        - Topic clusters
        """
        # Extract all keywords/topics
        all_keywords = []

        for article in articles:
            # From metadata
            keywords = article.get("keywords", [])
            all_keywords.extend([k.lower() for k in keywords])

            # From title (simple extraction)
            title = article.get("title", "")
            title_words = [w.lower() for w in title.split() if len(w) > 4]
            all_keywords.extend(title_words)

        keyword_counts = Counter(all_keywords)
        top_topics = keyword_counts.most_common(top_n)

        # Calculate topic diversity (Shannon entropy)
        total_keywords = len(all_keywords)
        if total_keywords > 0:
            diversity = -sum(
                (count / total_keywords) * (count / total_keywords)
                for count in keyword_counts.values()
            )
        else:
            diversity = 0

        return {
            "top_topics": [
                {"topic": topic, "count": count, "percentage": round((count/len(articles))*100, 1)}
                for topic, count in top_topics
            ],
            "unique_topics": len(keyword_counts),
            "topic_diversity": round(diversity, 2),
            "avg_topics_per_article": round(len(all_keywords) / len(articles), 1) if articles else 0
        }

    def analyze_format_distribution(self, articles: List[Dict]) -> Dict:
        """
        Analyze content format distribution

        Categorizes articles by format based on heuristics
        """
        formats = Counter()

        for article in articles:
            article_format = self._detect_format(article)
            formats[article_format] += 1

        total = sum(formats.values())

        return {
            format_name: {
                "count": count,
                "percentage": round((count / total) * 100, 1)
            }
            for format_name, count in formats.items()
        }

    def analyze_keywords(self, articles: List[Dict], top_n: int = 20) -> Dict:
        """
        Analyze keyword usage

        Returns most frequent keywords and their trends
        """
        all_keywords = []

        for article in articles:
            keywords = article.get("keywords", [])
            all_keywords.extend([k.lower() for k in keywords])

        keyword_counts = Counter(all_keywords)

        return {
            "total_unique_keywords": len(keyword_counts),
            "top_keywords": [
                {"keyword": kw, "count": count}
                for kw, count in keyword_counts.most_common(top_n)
            ],
            "avg_keywords_per_article": round(len(all_keywords) / len(articles), 1) if articles else 0
        }

    def analyze_temporal_patterns(self, articles: List[Dict]) -> Dict:
        """
        Analyze temporal patterns in publishing

        Returns:
        - Monthly distribution
        - Seasonal patterns
        - Publishing velocity
        """
        dated_articles = [a for a in articles if a.get("publish_date")]

        if not dated_articles:
            return {}

        # Group by month
        monthly_counts = Counter()

        for article in dated_articles:
            pub_date = article["publish_date"]
            if isinstance(pub_date, str):
                pub_date = datetime.fromisoformat(pub_date)

            month_key = pub_date.strftime("%Y-%m")
            monthly_counts[month_key] += 1

        # Recent velocity (last 30 days)
        cutoff_date = datetime.now() - timedelta(days=30)
        recent_count = sum(
            1 for a in dated_articles
            if a["publish_date"] >= cutoff_date
        )

        return {
            "monthly_distribution": dict(monthly_counts.most_common(12)),
            "recent_velocity": recent_count,
            "most_active_month": monthly_counts.most_common(1)[0] if monthly_counts else None
        }

    def estimate_content_quality(self, articles: List[Dict]) -> Dict:
        """
        Estimate content quality based on available metrics

        Quality indicators:
        - Article length (longer often = more comprehensive)
        - Presence of images
        - Metadata completeness
        """
        quality_scores = []

        for article in articles:
            score = 0

            # Length score (0-40 points)
            word_count = len(article.get("text", "").split())
            if word_count > 1500:
                score += 40
            elif word_count > 800:
                score += 30
            elif word_count > 500:
                score += 20
            else:
                score += 10

            # Image score (0-20 points)
            image_count = len(article.get("images", []))
            score += min(20, image_count * 5)

            # Metadata score (0-20 points)
            if article.get("meta_description"):
                score += 10
            if article.get("keywords"):
                score += 10

            # Summary score (0-20 points)
            if article.get("summary"):
                score += 20

            quality_scores.append(score)

        return {
            "avg_quality_score": round(statistics.mean(quality_scores), 1) if quality_scores else 0,
            "median_quality_score": int(statistics.median(quality_scores)) if quality_scores else 0,
            "quality_distribution": {
                "high": sum(1 for s in quality_scores if s >= 70),
                "medium": sum(1 for s in quality_scores if 40 <= s < 70),
                "low": sum(1 for s in quality_scores if s < 40)
            }
        }

    def identify_content_gaps(
        self,
        client_topics: List[str],
        competitor_articles: List[Dict]
    ) -> List[Dict]:
        """
        Identify content gaps (topics competitor covers but client doesn't)

        Args:
            client_topics: List of client's topics
            competitor_articles: Competitor's articles

        Returns:
            List of gap opportunities
        """
        # Extract competitor topics
        competitor_topics = Counter()

        for article in competitor_articles:
            keywords = article.get("keywords", [])
            for kw in keywords:
                competitor_topics[kw.lower()] += 1

        # Find gaps (topics competitor has but client doesn't)
        client_topics_lower = [t.lower() for t in client_topics]

        gaps = []
        for topic, count in competitor_topics.most_common(20):
            if topic not in client_topics_lower:
                gaps.append({
                    "topic": topic,
                    "competitor_articles": count,
                    "opportunity_score": count  # Simple: more articles = bigger opportunity
                })

        # Sort by opportunity score
        gaps.sort(key=lambda x: x["opportunity_score"], reverse=True)

        return gaps[:10]  # Top 10 gaps

    def _categorize_lengths(self, word_counts: List[int]) -> Dict[str, int]:
        """Categorize articles by length"""
        categories = {
            "short": 0,      # < 500 words
            "medium": 0,     # 500-1500 words
            "long": 0,       # 1500-3000 words
            "very_long": 0   # > 3000 words
        }

        for count in word_counts:
            if count < 500:
                categories["short"] += 1
            elif count < 1500:
                categories["medium"] += 1
            elif count < 3000:
                categories["long"] += 1
            else:
                categories["very_long"] += 1

        return categories

    def _detect_format(self, article: Dict) -> str:
        """Detect article format based on heuristics"""
        title = article.get("title", "").lower()
        word_count = len(article.get("text", "").split())

        # Heuristic rules
        if any(word in title for word in ["guide", "tutorial", "how to", "comment"]):
            return "guide"
        elif any(word in title for word in ["interview", "rencontre", "entretien"]):
            return "interview"
        elif any(word in title for word in ["étude", "case study", "analyse"]):
            return "case_study"
        elif word_count < 500:
            return "news"
        elif word_count > 2000:
            return "long_form"
        else:
            return "article"

    def _empty_analysis(self, competitor_name: str) -> Dict:
        """Return empty analysis structure"""
        return {
            "competitor_name": competitor_name,
            "total_articles": 0,
            "error": "No articles to analyze"
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Sample articles
    sample_articles = [
        {
            "title": "Guide to AI in Business",
            "text": " ".join(["word"] * 1200),
            "keywords": ["AI", "business", "guide"],
            "images": ["img1.jpg", "img2.jpg"],
            "publish_date": datetime.now() - timedelta(days=5),
            "meta_description": "Learn about AI",
            "summary": "AI guide summary"
        },
        {
            "title": "Machine Learning Tutorial",
            "text": " ".join(["word"] * 1500),
            "keywords": ["ML", "tutorial", "python"],
            "images": ["img1.jpg"],
            "publish_date": datetime.now() - timedelta(days=10),
            "meta_description": "ML tutorial",
            "summary": "ML summary"
        },
    ]

    analyzer = CompetitorAnalyzer()

    print("=== COMPETITOR ANALYSIS ===\n")
    analysis = analyzer.analyze_competitor(sample_articles, "Tech Blog Inc")

    print(f"Total Articles: {analysis['total_articles']}")
    print(f"\nPublication Frequency:")
    for key, value in analysis['publication_metrics'].items():
        print(f"  {key}: {value}")

    print(f"\nContent Metrics:")
    for key, value in analysis['content_metrics'].items():
        print(f"  {key}: {value}")

    print(f"\nTop Topics:")
    for topic in analysis['topic_coverage']['top_topics']:
        print(f"  {topic['topic']}: {topic['count']} ({topic['percentage']}%)")
