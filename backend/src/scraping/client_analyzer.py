"""
Client Site Analyzer - Extract client writing style and thematic domains

This module analyzes the client's website to understand:
- Writing style (tone, length, complexity)
- Thematic domains (via semantic clustering)
- Publication frequency
- Content formats
- Keywords and topics
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Tuple, Optional
import numpy as np
from datetime import datetime, timedelta
from collections import Counter
import logging
import time

# These imports will work when dependencies are installed
try:
    from sentence_transformers import SentenceTransformer
    from sklearn.cluster import KMeans
    import spacy
    from newspaper import Article
    import textstat
except ImportError as e:
    logging.warning(f"Some dependencies not installed: {e}")

from .content_scraper import ContentScraper

logger = logging.getLogger(__name__)


class ClientSiteAnalyzer:
    """
    Analyzes client website to extract editorial profile

    Extracts:
    - Writing style metrics (length, tone, complexity)
    - Thematic domains (semantic clustering)
    - Publication patterns
    - Content formats
    - Keyword extraction

    Example:
        >>> analyzer = ClientSiteAnalyzer("https://client-site.com")
        >>> profile = analyzer.analyze_full_site()
        >>> print(profile['style']['avg_length'])  # 1200 words
    """

    def __init__(
        self,
        site_url: str,
        embeddings_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        spacy_model: str = "fr_core_news_lg"
    ):
        """
        Initialize ClientSiteAnalyzer

        Args:
            site_url: Client website URL
            embeddings_model: Sentence transformer model
            spacy_model: spaCy model for NLP
        """
        self.site_url = site_url
        self.embeddings_model_name = embeddings_model
        self.spacy_model_name = spacy_model

        # Initialize scraper
        self.scraper = ContentScraper(
            user_agent="EditorialBot/1.0 (Client Analysis)"
        )

        # Lazy load heavy models
        self._embedder = None
        self._nlp = None

        logger.info(f"ClientSiteAnalyzer initialized for: {site_url}")

    @property
    def embedder(self):
        """Lazy load sentence transformer"""
        if self._embedder is None:
            logger.info(f"Loading embeddings model: {self.embeddings_model_name}")
            self._embedder = SentenceTransformer(self.embeddings_model_name)
        return self._embedder

    @property
    def nlp(self):
        """Lazy load spaCy model"""
        if self._nlp is None:
            logger.info(f"Loading spaCy model: {self.spacy_model_name}")
            try:
                self._nlp = spacy.load(self.spacy_model_name)
            except OSError:
                logger.error(
                    f"spaCy model '{self.spacy_model_name}' not found. "
                    f"Run: python -m spacy download {self.spacy_model_name}"
                )
                raise
        return self._nlp

    def analyze_full_site(
        self,
        max_articles: int = 100,
        n_clusters: int = 5
    ) -> Dict:
        """
        Complete site analysis

        Args:
            max_articles: Maximum articles to analyze
            n_clusters: Number of thematic clusters

        Returns:
            Complete editorial profile dictionary

        Example result:
        {
            'domains': ['tech', 'marketing', 'finance'],
            'style': {
                'avg_length': 1200,
                'reading_level': 'intermediate',
                'tone': 'professional',
                'formality_score': 0.7
            },
            'formats': {
                'article': 60,
                'guide': 25,
                'news': 15
            },
            'publication_frequency': {
                'weekly_avg': 3.5,
                'trend': 'stable'
            },
            'keywords': ['innovation', 'stratégie', 'digital']
        }
        """
        logger.info(f"Starting full site analysis for: {self.site_url}")

        # 1. Scrape all articles
        articles = self.scraper.scrape_competitor_articles(
            self.site_url,
            max_articles=max_articles,
            days_back=365  # Analyze last year
        )

        if not articles:
            logger.error("No articles found to analyze")
            return self._empty_profile()

        logger.info(f"Analyzing {len(articles)} articles")

        # 2. Analyze writing style
        style = self.analyze_writing_style(articles)

        # 3. Extract thematic domains
        domains = self.extract_thematic_domains(articles, n_clusters)

        # 4. Detect content formats
        formats = self.detect_content_formats(articles)

        # 5. Analyze publication frequency
        frequency = self.analyze_publication_frequency(articles)

        # 6. Extract top keywords
        keywords = self.extract_top_keywords(articles, top_n=20)

        profile = {
            "domains": domains,
            "style": style,
            "formats": formats,
            "publication_frequency": frequency,
            "keywords": keywords,
            "total_articles": len(articles),
            "analysis_date": datetime.now().isoformat(),
            "site_url": self.site_url
        }

        logger.info("Site analysis completed successfully")

        return profile

    def analyze_writing_style(self, articles: List[Dict]) -> Dict:
        """
        Analyze writing style across articles

        Metrics:
        - Average word count
        - Average sentence count
        - Reading level (Flesch Reading Ease)
        - Formality score
        - Tone detection

        Args:
            articles: List of article dictionaries

        Returns:
            Style metrics dictionary
        """
        logger.info("Analyzing writing style")

        word_counts = []
        sentence_counts = []
        reading_levels = []

        for article in articles:
            text = article.get("text", "")

            if not text:
                continue

            # Word count
            words = len(text.split())
            word_counts.append(words)

            # Sentence count
            doc = self.nlp(text[:5000])  # Limit for performance
            sentences = len(list(doc.sents))
            sentence_counts.append(sentences)

            # Reading level
            try:
                reading_level = textstat.flesch_reading_ease(text)
                reading_levels.append(reading_level)
            except:
                pass

        # Calculate averages
        avg_words = int(np.mean(word_counts)) if word_counts else 0
        avg_sentences = int(np.mean(sentence_counts)) if sentence_counts else 0
        avg_reading_level = np.mean(reading_levels) if reading_levels else 50

        # Categorize reading level
        reading_category = self._categorize_reading_level(avg_reading_level)

        # Detect tone
        tone = self._detect_tone(articles)

        # Calculate formality
        formality = self._calculate_formality(articles)

        return {
            "avg_length": avg_words,
            "avg_sentences": avg_sentences,
            "reading_level": reading_category,
            "reading_score": round(avg_reading_level, 1),
            "tone": tone,
            "formality_score": formality
        }

    def extract_thematic_domains(
        self,
        articles: List[Dict],
        n_clusters: int = 5
    ) -> List[str]:
        """
        Extract thematic domains via semantic clustering

        Uses sentence embeddings + K-means clustering to identify
        main thematic domains in the content.

        Args:
            articles: List of articles
            n_clusters: Number of thematic clusters

        Returns:
            List of domain names
        """
        logger.info(f"Extracting thematic domains (n_clusters={n_clusters})")

        if len(articles) < n_clusters:
            logger.warning(f"Not enough articles ({len(articles)}) for {n_clusters} clusters")
            n_clusters = max(1, len(articles) // 2)

        # Create text representations (title + beginning of text)
        texts = [
            f"{a.get('title', '')} {a.get('text', '')[:500]}"
            for a in articles
        ]

        # Generate embeddings
        logger.info("Generating embeddings")
        embeddings = self.embedder.encode(texts, show_progress_bar=False)

        # Clustering
        logger.info("Performing K-means clustering")
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(embeddings)

        # Name each cluster
        domains = []
        for cluster_id in range(n_clusters):
            # Get articles in this cluster
            cluster_articles = [
                articles[i] for i, c in enumerate(clusters) if c == cluster_id
            ]

            # Extract cluster name
            domain_name = self._extract_cluster_name(cluster_articles)
            domains.append(domain_name)

        logger.info(f"Identified domains: {domains}")

        return domains

    def _extract_cluster_name(self, articles: List[Dict]) -> str:
        """
        Extract representative name for a cluster

        Uses named entity recognition and keyword extraction

        Args:
            articles: Articles in cluster

        Returns:
            Cluster name string
        """
        all_entities = []
        all_keywords = []

        # Extract entities and keywords from cluster articles
        for article in articles[:10]:  # Limit for performance
            text = article.get("text", "")[:2000]

            # Named entities
            doc = self.nlp(text)
            entities = [
                ent.text.lower()
                for ent in doc.ents
                if ent.label_ in ["ORG", "PRODUCT", "EVENT", "TOPIC"]
            ]
            all_entities.extend(entities)

            # Keywords from metadata
            keywords = article.get("keywords", [])
            all_keywords.extend([k.lower() for k in keywords])

        # Combine and count
        all_terms = all_entities + all_keywords
        term_counts = Counter(all_terms)

        # Get top 3 terms
        top_terms = term_counts.most_common(3)

        if top_terms:
            return " / ".join([term[0] for term in top_terms])
        else:
            return "General"

    def detect_content_formats(self, articles: List[Dict]) -> Dict[str, float]:
        """
        Detect content format distribution

        Formats:
        - Article (standard)
        - Guide (how-to, tutorial)
        - News (short, recent)
        - Interview
        - Case study

        Args:
            articles: List of articles

        Returns:
            Format distribution (percentages)
        """
        logger.info("Detecting content formats")

        formats = {
            "article": 0,
            "guide": 0,
            "tutorial": 0,
            "news": 0,
            "interview": 0,
            "case_study": 0
        }

        for article in articles:
            title = article.get("title", "").lower()
            text = article.get("text", "")
            word_count = len(text.split())

            # Classification rules
            if any(word in title for word in ["guide", "tutorial", "how to", "comment"]):
                formats["guide"] += 1
            elif any(word in title for word in ["interview", "rencontre", "échange", "entretien"]):
                formats["interview"] += 1
            elif any(word in title for word in ["étude de cas", "case study", "retour d'expérience"]):
                formats["case_study"] += 1
            elif word_count < 500:
                formats["news"] += 1
            else:
                formats["article"] += 1

        # Convert to percentages
        total = sum(formats.values())

        if total == 0:
            return {}

        percentages = {
            k: round((v / total) * 100, 1)
            for k, v in formats.items()
            if v > 0
        }

        return percentages

    def analyze_publication_frequency(self, articles: List[Dict]) -> Dict:
        """
        Analyze publication frequency and trends

        Args:
            articles: List of articles with publish_date

        Returns:
            Frequency metrics
        """
        logger.info("Analyzing publication frequency")

        # Filter articles with dates
        dated_articles = [
            a for a in articles
            if a.get("publish_date") is not None
        ]

        if not dated_articles:
            return {
                "weekly_avg": 0,
                "monthly_avg": 0,
                "trend": "unknown"
            }

        # Sort by date
        dated_articles.sort(key=lambda x: x["publish_date"])

        # Calculate time span
        first_date = dated_articles[0]["publish_date"]
        last_date = dated_articles[-1]["publish_date"]
        time_span = (last_date - first_date).days

        if time_span < 1:
            time_span = 1

        # Calculate frequencies
        weeks = time_span / 7
        months = time_span / 30

        weekly_avg = len(dated_articles) / weeks if weeks > 0 else 0
        monthly_avg = len(dated_articles) / months if months > 0 else 0

        # Detect trend (compare recent vs older)
        mid_point = first_date + (last_date - first_date) / 2
        recent_count = sum(1 for a in dated_articles if a["publish_date"] >= mid_point)
        old_count = len(dated_articles) - recent_count

        if recent_count > old_count * 1.2:
            trend = "increasing"
        elif recent_count < old_count * 0.8:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "weekly_avg": round(weekly_avg, 1),
            "monthly_avg": round(monthly_avg, 1),
            "trend": trend,
            "time_span_days": time_span
        }

    def extract_top_keywords(
        self,
        articles: List[Dict],
        top_n: int = 20
    ) -> List[str]:
        """
        Extract top keywords across all articles

        Args:
            articles: List of articles
            top_n: Number of top keywords

        Returns:
            List of top keywords
        """
        logger.info(f"Extracting top {top_n} keywords")

        all_keywords = []

        for article in articles:
            # From metadata
            keywords = article.get("keywords", [])
            all_keywords.extend([k.lower() for k in keywords])

            # From text (named entities)
            text = article.get("text", "")[:2000]
            doc = self.nlp(text)

            entities = [
                ent.text.lower()
                for ent in doc.ents
                if len(ent.text) > 3
            ]
            all_keywords.extend(entities)

        # Count and get top N
        keyword_counts = Counter(all_keywords)
        top_keywords = [kw for kw, count in keyword_counts.most_common(top_n)]

        return top_keywords

    def _categorize_reading_level(self, score: float) -> str:
        """Categorize Flesch Reading Ease score"""
        if score >= 80:
            return "easy"
        elif score >= 60:
            return "intermediate"
        elif score >= 30:
            return "difficult"
        else:
            return "very difficult"

    def _detect_tone(self, articles: List[Dict]) -> str:
        """
        Detect overall tone (simplified heuristic)

        Returns: professional, casual, technical, etc.
        """
        # Simplified: look for indicators in text
        # In production, use sentiment analysis models

        sample_texts = " ".join([
            a.get("text", "")[:500] for a in articles[:5]
        ])

        sample_lower = sample_texts.lower()

        # Simple heuristics
        if "nous" in sample_lower or "notre" in sample_lower:
            return "professional"
        elif "tu" in sample_lower or "ton" in sample_lower:
            return "casual"
        else:
            return "neutral"

    def _calculate_formality(self, articles: List[Dict]) -> float:
        """
        Calculate formality score (0-1)

        Higher score = more formal
        """
        # Simplified: based on sentence length and word complexity
        # In production, use trained models

        avg_sentence_length = np.mean([
            len(a.get("text", "").split()) / max(1, len(list(self.nlp(a.get("text", "")[:1000]).sents)))
            for a in articles[:10]
        ])

        # Normalize to 0-1 (assuming 15-30 words per sentence for formal writing)
        formality = min(1.0, max(0.0, (avg_sentence_length - 10) / 20))

        return round(formality, 2)

    def _empty_profile(self) -> Dict:
        """Return empty profile on failure"""
        return {
            "domains": [],
            "style": {},
            "formats": {},
            "publication_frequency": {},
            "keywords": [],
            "total_articles": 0,
            "error": "No articles found"
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Test with a sample site
    analyzer = ClientSiteAnalyzer("https://example.com/blog")

    try:
        profile = analyzer.analyze_full_site(max_articles=10)

        print("\n=== CLIENT SITE PROFILE ===\n")
        print(f"Total articles analyzed: {profile['total_articles']}")
        print(f"\nThematic domains: {', '.join(profile['domains'])}")
        print(f"\nWriting style:")
        for key, value in profile['style'].items():
            print(f"  {key}: {value}")
        print(f"\nContent formats: {profile['formats']}")
        print(f"\nPublication frequency: {profile['publication_frequency']}")
        print(f"\nTop keywords: {', '.join(profile['keywords'][:10])}")

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
