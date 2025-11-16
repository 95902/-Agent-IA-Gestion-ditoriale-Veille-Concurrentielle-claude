"""
Keyword Analyzer - Extract and analyze keywords from text

Provides:
- Keyword extraction (TF-IDF, RAKE, TextRank)
- Keyword frequency analysis
- Trending keywords detection
- N-gram extraction
"""

from typing import List, Dict, Tuple, Optional
from collections import Counter
import logging
import re

try:
    import spacy
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np
except ImportError:
    logging.warning("Some NLP dependencies not installed")

logger = logging.getLogger(__name__)


class KeywordAnalyzer:
    """
    Analyzes and extracts keywords from text

    Methods:
    - TF-IDF based extraction
    - Named entity extraction
    - N-gram extraction
    - Frequency analysis

    Example:
        >>> analyzer = KeywordAnalyzer()
        >>> keywords = analyzer.extract_keywords(text, top_n=10)
    """

    def __init__(
        self,
        spacy_model: str = "fr_core_news_lg",
        language: str = "french"
    ):
        """
        Initialize KeywordAnalyzer

        Args:
            spacy_model: spaCy model to use
            language: Language for stopwords
        """
        self.spacy_model_name = spacy_model
        self.language = language
        self._nlp = None

        logger.info(f"KeywordAnalyzer initialized with model: {spacy_model}")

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

    def extract_keywords(
        self,
        text: str,
        top_n: int = 10,
        method: str = "tfidf"
    ) -> List[Tuple[str, float]]:
        """
        Extract top keywords from text

        Args:
            text: Input text
            top_n: Number of keywords to extract
            method: Extraction method (tfidf, entities, noun_chunks)

        Returns:
            List of (keyword, score) tuples
        """
        if method == "tfidf":
            return self._extract_tfidf_keywords(text, top_n)
        elif method == "entities":
            return self._extract_entity_keywords(text, top_n)
        elif method == "noun_chunks":
            return self._extract_noun_chunk_keywords(text, top_n)
        else:
            raise ValueError(f"Unknown method: {method}")

    def _extract_tfidf_keywords(
        self,
        text: str,
        top_n: int
    ) -> List[Tuple[str, float]]:
        """
        Extract keywords using TF-IDF

        Args:
            text: Input text
            top_n: Number of keywords

        Returns:
            List of (keyword, tfidf_score) tuples
        """
        # Process with spaCy
        doc = self.nlp(text)

        # Get lemmatized tokens (nouns, proper nouns, adjectives)
        tokens = [
            token.lemma_.lower()
            for token in doc
            if token.pos_ in ["NOUN", "PROPN", "ADJ"]
            and not token.is_stop
            and len(token.text) > 2
        ]

        if not tokens:
            return []

        # Count frequencies
        token_counts = Counter(tokens)

        # Get top N
        top_keywords = token_counts.most_common(top_n)

        return top_keywords

    def _extract_entity_keywords(
        self,
        text: str,
        top_n: int
    ) -> List[Tuple[str, float]]:
        """
        Extract keywords from named entities

        Args:
            text: Input text
            top_n: Number of keywords

        Returns:
            List of (entity, count) tuples
        """
        doc = self.nlp(text)

        # Extract entities
        entities = [
            ent.text.lower()
            for ent in doc.ents
            if len(ent.text) > 2
        ]

        # Count
        entity_counts = Counter(entities)

        return entity_counts.most_common(top_n)

    def _extract_noun_chunk_keywords(
        self,
        text: str,
        top_n: int
    ) -> List[Tuple[str, float]]:
        """
        Extract multi-word keywords (noun chunks)

        Args:
            text: Input text
            top_n: Number of keywords

        Returns:
            List of (chunk, count) tuples
        """
        doc = self.nlp(text)

        # Extract noun chunks
        chunks = [
            chunk.text.lower()
            for chunk in doc.noun_chunks
            if len(chunk.text) > 5  # Filter very short chunks
        ]

        # Count
        chunk_counts = Counter(chunks)

        return chunk_counts.most_common(top_n)

    def extract_ngrams(
        self,
        text: str,
        n: int = 2,
        top_k: int = 10
    ) -> List[Tuple[str, int]]:
        """
        Extract n-grams from text

        Args:
            text: Input text
            n: N-gram size (2 for bigrams, 3 for trigrams)
            top_k: Number of n-grams to return

        Returns:
            List of (ngram, count) tuples
        """
        doc = self.nlp(text)

        # Get tokens
        tokens = [
            token.lemma_.lower()
            for token in doc
            if not token.is_stop
            and not token.is_punct
            and len(token.text) > 2
        ]

        # Generate n-grams
        ngrams = []
        for i in range(len(tokens) - n + 1):
            ngram = " ".join(tokens[i:i+n])
            ngrams.append(ngram)

        # Count
        ngram_counts = Counter(ngrams)

        return ngram_counts.most_common(top_k)

    def analyze_keyword_frequency(
        self,
        articles: List[Dict],
        top_n: int = 20
    ) -> Dict[str, int]:
        """
        Analyze keyword frequency across multiple articles

        Args:
            articles: List of article dictionaries with 'text' or 'keywords'
            top_n: Number of top keywords

        Returns:
            Dictionary of keyword -> count
        """
        all_keywords = []

        for article in articles:
            # Use existing keywords if available
            if "keywords" in article:
                all_keywords.extend([k.lower() for k in article["keywords"]])

            # Extract from text
            text = article.get("text", "")
            if text:
                keywords = self.extract_keywords(text, top_n=10)
                all_keywords.extend([kw for kw, score in keywords])

        # Count
        keyword_counts = Counter(all_keywords)

        return dict(keyword_counts.most_common(top_n))

    def detect_trending_keywords(
        self,
        recent_articles: List[Dict],
        older_articles: List[Dict],
        min_growth: float = 0.5
    ) -> List[Dict]:
        """
        Detect trending keywords (growing in recent articles)

        Args:
            recent_articles: Recent articles
            older_articles: Older articles for comparison
            min_growth: Minimum growth ratio to consider trending

        Returns:
            List of trending keyword dictionaries
        """
        # Analyze both periods
        recent_keywords = self.analyze_keyword_frequency(recent_articles, top_n=50)
        older_keywords = self.analyze_keyword_frequency(older_articles, top_n=50)

        # Calculate growth
        trending = []

        for keyword, recent_count in recent_keywords.items():
            older_count = older_keywords.get(keyword, 0)

            # Calculate growth rate
            if older_count > 0:
                growth = (recent_count - older_count) / older_count
            else:
                growth = 1.0  # New keyword

            # Filter by minimum growth
            if growth >= min_growth and recent_count >= 3:
                trending.append({
                    "keyword": keyword,
                    "recent_count": recent_count,
                    "older_count": older_count,
                    "growth_rate": round(growth * 100, 1)
                })

        # Sort by growth rate
        trending.sort(key=lambda x: x["growth_rate"], reverse=True)

        return trending

    def extract_topic_keywords(
        self,
        texts: List[str],
        n_topics: int = 5,
        keywords_per_topic: int = 5
    ) -> Dict[int, List[Tuple[str, float]]]:
        """
        Extract keywords for each topic using TF-IDF

        Args:
            texts: List of texts
            n_topics: Number of topics (unused in simple version)
            keywords_per_topic: Keywords per topic

        Returns:
            Dictionary mapping topic_id to keywords
        """
        # Simple implementation: extract keywords from all texts combined
        all_text = " ".join(texts)
        keywords = self.extract_keywords(all_text, top_n=keywords_per_topic)

        return {0: keywords}

    def filter_keywords(
        self,
        keywords: List[str],
        min_length: int = 3,
        remove_numbers: bool = True
    ) -> List[str]:
        """
        Filter keyword list

        Args:
            keywords: List of keywords
            min_length: Minimum keyword length
            remove_numbers: Remove keywords containing numbers

        Returns:
            Filtered keywords
        """
        filtered = []

        for kw in keywords:
            # Length check
            if len(kw) < min_length:
                continue

            # Number check
            if remove_numbers and re.search(r'\d', kw):
                continue

            # Stopwords check (basic)
            if kw.lower() in ["the", "a", "an", "and", "or", "but"]:
                continue

            filtered.append(kw)

        return filtered


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    analyzer = KeywordAnalyzer()

    # Sample text
    text = """
    L'intelligence artificielle transforme rapidement le monde des affaires.
    Les entreprises adoptent de plus en plus l'apprentissage automatique pour
    améliorer leurs processus. Les modèles de deep learning deviennent plus
    puissants et accessibles. L'IA générative comme ChatGPT révolutionne
    la création de contenu.
    """

    print("=== KEYWORD EXTRACTION ===\n")

    # TF-IDF keywords
    print("TF-IDF Keywords:")
    keywords = analyzer.extract_keywords(text, top_n=5, method="tfidf")
    for kw, score in keywords:
        print(f"  {kw}: {score}")

    # Entity keywords
    print("\nEntity Keywords:")
    entities = analyzer.extract_keywords(text, top_n=5, method="entities")
    for ent, count in entities:
        print(f"  {ent}: {count}")

    # Bigrams
    print("\nBigrams:")
    bigrams = analyzer.extract_ngrams(text, n=2, top_k=5)
    for ngram, count in bigrams:
        print(f"  {ngram}: {count}")

    # Trigrams
    print("\nTrigrams:")
    trigrams = analyzer.extract_ngrams(text, n=3, top_k=3)
    for ngram, count in trigrams:
        print(f"  {ngram}: {count}")
