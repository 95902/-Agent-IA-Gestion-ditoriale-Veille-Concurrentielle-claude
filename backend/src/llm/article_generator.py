"""
Article Generator - Generate original articles using local LLM

Features:
- Generate articles from topics and insights
- Style matching to client profile
- Originality checking
- Rewriting for uniqueness
"""

from typing import Dict, List, Optional
import logging

from .local_llm import LocalLLM
from ..nlp.embeddings import EmbeddingsManager

logger = logging.getLogger(__name__)


class ArticleGenerator:
    """
    Generates original articles using local LLM

    Workflow:
    1. Build prompt from topic + competitor insights + client style
    2. Generate article with LLM
    3. Check originality vs sources
    4. Rewrite if too similar
    5. Return article + metadata

    Example:
        >>> generator = ArticleGenerator(llm_model_path="./models/mistral.gguf")
        >>> article = generator.generate_article(
        ...     topic="L'IA dans le marketing",
        ...     competitor_insights=[...],
        ...     client_style={...}
        ... )
    """

    def __init__(
        self,
        llm: Optional[LocalLLM] = None,
        llm_model_path: Optional[str] = None,
        embeddings_manager: Optional[EmbeddingsManager] = None,
        originality_threshold: float = 0.3
    ):
        """
        Initialize ArticleGenerator

        Args:
            llm: LocalLLM instance (or provide llm_model_path)
            llm_model_path: Path to LLM model if llm not provided
            embeddings_manager: EmbeddingsManager for similarity checks
            originality_threshold: Max similarity to sources (0-1)
        """
        # Initialize LLM
        if llm is not None:
            self.llm = llm
        elif llm_model_path is not None:
            self.llm = LocalLLM(model_path=llm_model_path)
        else:
            raise ValueError("Either llm or llm_model_path must be provided")

        # Initialize embeddings manager
        self.embeddings = embeddings_manager or EmbeddingsManager()

        self.originality_threshold = originality_threshold

        logger.info("ArticleGenerator initialized")

    def generate_article(
        self,
        topic: str,
        competitor_insights: Optional[List[Dict]] = None,
        client_style: Optional[Dict] = None,
        target_length: int = 1200,
        language: str = "français"
    ) -> Dict:
        """
        Generate complete article

        Args:
            topic: Article topic/subject
            competitor_insights: Insights from competitor analysis
            client_style: Client writing style profile
            target_length: Target word count
            language: Article language

        Returns:
            Dictionary with:
            - title: Article title
            - content: Full article text
            - summary: Article summary
            - keywords: Extracted keywords
            - metadata: Generation metadata
            - originality_score: Originality check result
        """
        logger.info(f"Generating article: {topic}")

        # Build prompt
        prompt = self._build_article_prompt(
            topic=topic,
            competitor_insights=competitor_insights,
            client_style=client_style,
            target_length=target_length,
            language=language
        )

        # Generate article
        raw_content = self.llm.generate(
            prompt,
            max_tokens=target_length * 2,  # Allow extra tokens
            temperature=0.7
        )

        # Parse generated content
        article_data = self._parse_generated_article(raw_content)

        # Check originality
        if competitor_insights:
            source_texts = [
                insight.get("text", "")
                for insight in competitor_insights
                if "text" in insight
            ]

            originality_score = self._check_originality(
                article_data["content"],
                source_texts
            )

            article_data["originality_score"] = originality_score

            # Rewrite if too similar
            if originality_score < (1 - self.originality_threshold):
                logger.warning(
                    f"Low originality: {originality_score:.2f}, rewriting..."
                )
                article_data = self._rewrite_article(article_data, source_texts)

        # Add metadata
        article_data["metadata"] = {
            "topic": topic,
            "target_length": target_length,
            "actual_length": len(article_data["content"].split()),
            "language": language,
            "model": self.llm.model_type,
            "temperature": self.llm.temperature
        }

        logger.info(
            f"Article generated: {article_data['metadata']['actual_length']} words, "
            f"originality: {article_data.get('originality_score', 'N/A')}"
        )

        return article_data

    def _build_article_prompt(
        self,
        topic: str,
        competitor_insights: Optional[List[Dict]],
        client_style: Optional[Dict],
        target_length: int,
        language: str
    ) -> str:
        """
        Build comprehensive prompt for article generation

        Includes:
        - Topic and objectives
        - Competitor insights (trends, keywords)
        - Client style guidelines
        - Length and format requirements
        """
        # System prompt (style guide)
        system_prompt = self._build_system_prompt(client_style, language)

        # Insights summary
        insights_text = self._format_insights(competitor_insights)

        # User prompt
        user_prompt = f"""Écris un article original et de qualité sur le sujet suivant :

SUJET : {topic}

CONTEXTE ET TENDANCES :
{insights_text}

CONSIGNES :
- Longueur cible : {target_length} mots
- Langue : {language}
- Structure : Introduction, 3-4 sections avec sous-titres (##), Conclusion
- Ton : Professionnel et informatif
- Originalité : NE PAS copier les sources, seulement s'en inspirer
- Apporter de la valeur : Insights originaux, conseils pratiques
- Utiliser des exemples concrets

FORMAT DE SORTIE :
Titre: [Titre accrocheur]

Introduction: [Introduction engageante]

## Section 1
[Contenu...]

## Section 2
[Contenu...]

## Section 3
[Contenu...]

Conclusion: [Conclusion avec appel à l'action]

Mots-clés: [5-7 mots-clés séparés par des virgules]

ARTICLE :
"""

        # Combine system and user prompts
        full_prompt = self.llm.generate_with_system_prompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=target_length * 2
        )

        return full_prompt

    def _build_system_prompt(
        self,
        client_style: Optional[Dict],
        language: str
    ) -> str:
        """Build system prompt with style guidelines"""
        if not client_style:
            return f"Tu es un expert en rédaction d'articles de blog professionnels en {language}."

        style_guidelines = []

        # Tone
        if "tone" in client_style:
            style_guidelines.append(f"Ton : {client_style['tone']}")

        # Length preference
        if "avg_length" in client_style:
            style_guidelines.append(
                f"Longueur typique : environ {client_style['avg_length']} mots"
            )

        # Reading level
        if "reading_level" in client_style:
            style_guidelines.append(
                f"Niveau de lecture : {client_style['reading_level']}"
            )

        guidelines_text = "\n".join(style_guidelines)

        return f"""Tu es un expert en rédaction d'articles de blog professionnels.

STYLE À RESPECTER :
{guidelines_text}

OBJECTIFS :
- Créer du contenu original et de qualité
- Respecter le style du client
- Apporter de la valeur aux lecteurs
- Être informatif et engageant
"""

    def _format_insights(
        self,
        competitor_insights: Optional[List[Dict]]
    ) -> str:
        """Format competitor insights for prompt"""
        if not competitor_insights:
            return "Aucun contexte spécifique fourni."

        insights_parts = []

        # Extract trends and keywords
        all_keywords = []
        for insight in competitor_insights[:5]:  # Limit to top 5
            if "keywords" in insight:
                all_keywords.extend(insight["keywords"])

            if "title" in insight:
                insights_parts.append(f"- {insight['title']}")

        # Summarize keywords
        if all_keywords:
            from collections import Counter
            top_keywords = Counter(all_keywords).most_common(10)
            keywords_text = ", ".join([kw for kw, _ in top_keywords])
            insights_parts.append(f"\nMots-clés populaires : {keywords_text}")

        return "\n".join(insights_parts) if insights_parts else "Aucun insight disponible."

    def _parse_generated_article(self, raw_content: str) -> Dict:
        """
        Parse LLM output into structured article

        Extracts:
        - Title
        - Content
        - Keywords
        """
        lines = raw_content.strip().split("\n")

        article = {
            "title": "",
            "content": "",
            "summary": "",
            "keywords": []
        }

        # Simple parsing logic
        content_lines = []
        in_content = False

        for line in lines:
            line = line.strip()

            if not article["title"] and (line.startswith("Titre:") or line.startswith("#")):
                article["title"] = line.replace("Titre:", "").replace("#", "").strip()
            elif line.startswith("Mots-clés:") or line.startswith("Keywords:"):
                keywords_text = line.split(":", 1)[1].strip()
                article["keywords"] = [
                    kw.strip() for kw in keywords_text.split(",")
                ]
            elif line:
                content_lines.append(line)

        article["content"] = "\n\n".join(content_lines)

        # Extract summary (first paragraph)
        paragraphs = article["content"].split("\n\n")
        if paragraphs:
            article["summary"] = paragraphs[0][:500]  # First 500 chars

        # Fallback title
        if not article["title"] and paragraphs:
            article["title"] = paragraphs[0][:100]

        return article

    def _check_originality(
        self,
        generated_text: str,
        source_texts: List[str]
    ) -> float:
        """
        Check originality vs source texts

        Returns:
            Originality score (0-1, higher = more original)
        """
        if not source_texts:
            return 1.0

        # Get maximum similarity to any source
        max_similarity = 0.0

        for source_text in source_texts:
            if not source_text:
                continue

            similarity = self.embeddings.compute_similarity(
                generated_text[:2000],  # Limit for performance
                source_text[:2000]
            )

            max_similarity = max(max_similarity, similarity)

        # Convert to originality score (1 - similarity)
        originality = 1.0 - max_similarity

        logger.debug(
            f"Originality check: max_similarity={max_similarity:.2f}, "
            f"originality={originality:.2f}"
        )

        return originality

    def _rewrite_article(
        self,
        article: Dict,
        source_texts: List[str],
        max_attempts: int = 2
    ) -> Dict:
        """
        Rewrite article to improve originality

        Args:
            article: Original article
            source_texts: Source texts to avoid similarity with
            max_attempts: Maximum rewrite attempts

        Returns:
            Rewritten article
        """
        logger.info("Rewriting article for better originality")

        rewrite_prompt = f"""Réécris l'article suivant de manière COMPLÈTEMENT ORIGINALE.

ARTICLE ORIGINAL :
{article['content'][:1000]}

CONSIGNES :
- Garde le même sujet et les mêmes idées principales
- Réécris avec tes propres mots de manière totalement différente
- Apporte de nouveaux exemples et perspectives
- Restructure les sections
- Assure une originalité maximale

ARTICLE RÉÉCRIT :
"""

        rewritten_content = self.llm.generate(
            rewrite_prompt,
            temperature=0.8,  # Higher temperature for more variation
            max_tokens=2000
        )

        # Update article
        rewritten_article = article.copy()
        rewritten_article["content"] = rewritten_content

        # Re-check originality
        new_originality = self._check_originality(rewritten_content, source_texts)
        rewritten_article["originality_score"] = new_originality

        logger.info(f"Rewrite complete, new originality: {new_originality:.2f}")

        return rewritten_article


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    from pathlib import Path

    model_path = "./models/llm/mistral-7b-instruct.gguf"

    if not Path(model_path).exists():
        print("Model not found. Please download a model first.")
        exit(1)

    # Create generator
    generator = ArticleGenerator(llm_model_path=model_path)

    # Generate article
    article = generator.generate_article(
        topic="Les avantages de l'intelligence artificielle pour les PME",
        target_length=800,
        language="français"
    )

    print("\n=== GENERATED ARTICLE ===\n")
    print(f"Title: {article['title']}\n")
    print(f"Content ({article['metadata']['actual_length']} words):")
    print(article['content'][:500], "...\n")
    print(f"Keywords: {', '.join(article['keywords'])}\n")
    print(f"Originality: {article.get('originality_score', 'N/A')}")
