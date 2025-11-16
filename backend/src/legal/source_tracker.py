"""
Source Tracker - Track and attribute all content sources

Maintains audit trail of:
- Source articles used for inspiration
- Attribution information
- Usage timestamps
- Compliance verification
"""

from typing import List, Dict, Optional
from datetime import datetime
import hashlib
import logging
import json

logger = logging.getLogger(__name__)


class SourceTracker:
    """
    Tracks source attribution for legal compliance

    Features:
    - Record source usage
    - Generate attribution metadata
    - Create audit trail
    - Export compliance reports

    Example:
        >>> tracker = SourceTracker()
        >>> tracker.record_source_usage(
        ...     article_id=123,
        ...     sources=[{"url": "...", "title": "..."}]
        ... )
    """

    def __init__(self):
        """Initialize SourceTracker"""
        self.usage_records = []
        logger.info("SourceTracker initialized")

    def record_source_usage(
        self,
        generated_article_id: Optional[int],
        generated_article_title: str,
        sources: List[Dict],
        similarity_scores: Optional[Dict[str, float]] = None
    ) -> Dict:
        """
        Record source usage for a generated article

        Args:
            generated_article_id: ID of generated article (if saved)
            generated_article_title: Title of generated article
            sources: List of source articles used
            similarity_scores: Optional similarity scores per source

        Returns:
            Source usage record
        """
        record = {
            "record_id": self._generate_record_id(),
            "timestamp": datetime.utcnow().isoformat(),
            "generated_article_id": generated_article_id,
            "generated_article_title": generated_article_title,
            "sources": self._process_sources(sources),
            "similarity_scores": similarity_scores or {},
            "source_count": len(sources)
        }

        self.usage_records.append(record)

        logger.info(
            f"Recorded source usage: {generated_article_title} "
            f"({len(sources)} sources)"
        )

        return record

    def get_source_attribution(
        self,
        article_id: Optional[int] = None,
        article_title: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Get source attribution for an article

        Args:
            article_id: Article ID
            article_title: Article title

        Returns:
            Attribution record or None
        """
        for record in self.usage_records:
            if article_id and record["generated_article_id"] == article_id:
                return record
            elif article_title and record["generated_article_title"] == article_title:
                return record

        return None

    def generate_attribution_text(
        self,
        sources: List[Dict],
        format: str = "text"
    ) -> str:
        """
        Generate attribution text for sources

        Args:
            sources: List of source dictionaries
            format: Output format ('text', 'html', 'markdown')

        Returns:
            Formatted attribution text
        """
        if not sources:
            return ""

        if format == "text":
            attribution = "Sources:\n"
            for i, source in enumerate(sources, 1):
                title = source.get("title", "Unknown")
                url = source.get("url", "")
                attribution += f"{i}. {title}"
                if url:
                    attribution += f" - {url}"
                attribution += "\n"

        elif format == "html":
            attribution = "<h4>Sources</h4><ul>"
            for source in sources:
                title = source.get("title", "Unknown")
                url = source.get("url", "")
                if url:
                    attribution += f'<li><a href="{url}">{title}</a></li>'
                else:
                    attribution += f"<li>{title}</li>"
            attribution += "</ul>"

        elif format == "markdown":
            attribution = "## Sources\n\n"
            for i, source in enumerate(sources, 1):
                title = source.get("title", "Unknown")
                url = source.get("url", "")
                if url:
                    attribution += f"{i}. [{title}]({url})\n"
                else:
                    attribution += f"{i}. {title}\n"

        else:
            raise ValueError(f"Unknown format: {format}")

        return attribution

    def generate_compliance_metadata(
        self,
        article_id: int,
        sources: List[Dict],
        similarity_scores: Dict[str, float]
    ) -> Dict:
        """
        Generate compliance metadata for an article

        Includes:
        - Source URLs
        - Similarity scores
        - Verification timestamp
        - Compliance flags

        Args:
            article_id: Article ID
            sources: Source list
            similarity_scores: Similarity scores

        Returns:
            Compliance metadata dictionary
        """
        # Calculate max similarity
        max_similarity = max(similarity_scores.values()) if similarity_scores else 0.0

        # Determine compliance status
        if max_similarity > 0.3:
            compliance_status = "warning"
        else:
            compliance_status = "passed"

        metadata = {
            "article_id": article_id,
            "verification_timestamp": datetime.utcnow().isoformat(),
            "source_urls": [s.get("url") for s in sources if s.get("url")],
            "source_hashes": [
                self._hash_source(s) for s in sources
            ],
            "similarity_scores": similarity_scores,
            "max_similarity": max_similarity,
            "compliance_status": compliance_status,
            "source_count": len(sources)
        }

        return metadata

    def export_audit_trail(
        self,
        output_file: Optional[str] = None
    ) -> str:
        """
        Export complete audit trail

        Args:
            output_file: Optional file path to save JSON

        Returns:
            JSON string of audit trail
        """
        audit_trail = {
            "export_date": datetime.utcnow().isoformat(),
            "total_records": len(self.usage_records),
            "records": self.usage_records
        }

        json_output = json.dumps(audit_trail, indent=2, ensure_ascii=False)

        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(json_output)
            logger.info(f"Audit trail exported to {output_file}")

        return json_output

    def get_statistics(self) -> Dict:
        """
        Get source tracking statistics

        Returns:
            Statistics dictionary
        """
        if not self.usage_records:
            return {
                "total_records": 0,
                "total_sources_used": 0,
                "avg_sources_per_article": 0
            }

        total_sources = sum(r["source_count"] for r in self.usage_records)

        # Get unique sources
        unique_sources = set()
        for record in self.usage_records:
            for source in record["sources"]:
                if source.get("url"):
                    unique_sources.add(source["url"])

        return {
            "total_records": len(self.usage_records),
            "total_sources_used": total_sources,
            "unique_sources": len(unique_sources),
            "avg_sources_per_article": round(
                total_sources / len(self.usage_records), 1
            )
        }

    def _process_sources(self, sources: List[Dict]) -> List[Dict]:
        """Process and clean source data"""
        processed = []

        for source in sources:
            processed_source = {
                "url": source.get("url", ""),
                "title": source.get("title", "Unknown"),
                "source_hash": self._hash_source(source),
                "scraped_at": source.get("scraped_at", ""),
                "author": source.get("author", "")
            }
            processed.append(processed_source)

        return processed

    def _hash_source(self, source: Dict) -> str:
        """Generate hash for source tracking"""
        # Use URL or title for hashing
        identifier = source.get("url") or source.get("title") or ""
        return hashlib.md5(identifier.encode()).hexdigest()[:16]

    def _generate_record_id(self) -> str:
        """Generate unique record ID"""
        timestamp = datetime.utcnow().isoformat()
        return hashlib.md5(timestamp.encode()).hexdigest()[:12]

    def verify_source_compliance(
        self,
        sources: List[Dict]
    ) -> Dict:
        """
        Verify compliance of source usage

        Checks:
        - All sources have attribution info
        - robots.txt compliance
        - Appropriate licensing

        Args:
            sources: List of sources

        Returns:
            Verification result
        """
        issues = []
        warnings = []

        for i, source in enumerate(sources):
            # Check URL
            if not source.get("url"):
                warnings.append(f"Source {i+1} missing URL")

            # Check title
            if not source.get("title"):
                warnings.append(f"Source {i+1} missing title")

            # Check robots.txt verification
            if not source.get("robots_verified"):
                issues.append(f"Source {i+1} not verified against robots.txt")

        if issues:
            status = "failed"
        elif warnings:
            status = "warning"
        else:
            status = "passed"

        return {
            "status": status,
            "issues": issues,
            "warnings": warnings,
            "sources_checked": len(sources)
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    tracker = SourceTracker()

    # Example sources
    test_sources = [
        {
            "url": "https://example.com/article1",
            "title": "AI in Business",
            "author": "John Doe",
            "scraped_at": datetime.utcnow().isoformat(),
            "robots_verified": True
        },
        {
            "url": "https://example.com/article2",
            "title": "Machine Learning Trends",
            "author": "Jane Smith",
            "scraped_at": datetime.utcnow().isoformat(),
            "robots_verified": True
        }
    ]

    # Record usage
    record = tracker.record_source_usage(
        generated_article_id=123,
        generated_article_title="L'IA transforme les entreprises",
        sources=test_sources,
        similarity_scores={
            "https://example.com/article1": 0.25,
            "https://example.com/article2": 0.18
        }
    )

    print("\n=== SOURCE USAGE RECORD ===\n")
    print(f"Record ID: {record['record_id']}")
    print(f"Article: {record['generated_article_title']}")
    print(f"Sources: {record['source_count']}")

    # Generate attribution
    print("\n=== ATTRIBUTION (Text) ===\n")
    print(tracker.generate_attribution_text(test_sources, format="text"))

    print("\n=== ATTRIBUTION (Markdown) ===\n")
    print(tracker.generate_attribution_text(test_sources, format="markdown"))

    # Get statistics
    print("\n=== STATISTICS ===\n")
    stats = tracker.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")

    # Export audit trail
    print("\n=== AUDIT TRAIL ===\n")
    audit = tracker.export_audit_trail()
    print(audit[:500], "...\n")
