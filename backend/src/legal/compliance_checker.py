"""
Compliance Checker - Legal and ethical compliance verification

Ensures:
- No plagiarism (originality checking)
- Robots.txt compliance
- GDPR compliance
- Source attribution
- Content licensing
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging
import hashlib

logger = logging.getLogger(__name__)


class ComplianceChecker:
    """
    Checks legal and ethical compliance

    Verifications:
    - Plagiarism detection (similarity thresholds)
    - robots.txt compliance logging
    - GDPR data handling
    - Source tracking and attribution
    - Content originality scoring

    Example:
        >>> checker = ComplianceChecker()
        >>> result = checker.check_article_compliance(
        ...     article_content="...",
        ...     sources=["url1", "url2"]
        ... )
    """

    def __init__(
        self,
        plagiarism_threshold: float = 0.3,
        embeddings_manager=None
    ):
        """
        Initialize ComplianceChecker

        Args:
            plagiarism_threshold: Max similarity to sources (0-1)
            embeddings_manager: EmbeddingsManager for similarity checks
        """
        self.plagiarism_threshold = plagiarism_threshold
        self.embeddings = embeddings_manager

        logger.info(
            f"ComplianceChecker initialized (threshold={plagiarism_threshold})"
        )

    def check_article_compliance(
        self,
        article_content: str,
        article_title: str,
        sources: List[Dict],
        source_type: str = "generated"
    ) -> Dict:
        """
        Complete compliance check for an article

        Args:
            article_content: Article text
            article_title: Article title
            sources: List of source articles/insights used
            source_type: 'generated' or 'scraped'

        Returns:
            Compliance report dictionary
        """
        logger.info(f"Running compliance check for: {article_title}")

        report = {
            "article_title": article_title,
            "source_type": source_type,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {},
            "overall_status": "passed",  # passed, warning, failed
            "issues": [],
            "warnings": []
        }

        # 1. Plagiarism check (for generated content)
        if source_type == "generated" and sources:
            plagiarism_result = self.check_plagiarism(article_content, sources)
            report["checks"]["plagiarism"] = plagiarism_result

            if plagiarism_result["status"] == "failed":
                report["overall_status"] = "failed"
                report["issues"].append(plagiarism_result["message"])
            elif plagiarism_result["status"] == "warning":
                if report["overall_status"] == "passed":
                    report["overall_status"] = "warning"
                report["warnings"].append(plagiarism_result["message"])

        # 2. Source attribution check
        attribution_result = self.check_source_attribution(sources)
        report["checks"]["source_attribution"] = attribution_result

        # 3. Content hash (for tracking)
        content_hash = self.generate_content_hash(article_content)
        report["content_hash"] = content_hash

        # 4. GDPR compliance (basic checks)
        gdpr_result = self.check_gdpr_compliance(article_content, sources)
        report["checks"]["gdpr"] = gdpr_result

        if gdpr_result["status"] == "warning":
            if report["overall_status"] == "passed":
                report["overall_status"] = "warning"
            report["warnings"].extend(gdpr_result.get("warnings", []))

        # 5. robots.txt compliance (for scraped content)
        if source_type == "scraped" and sources:
            robots_result = self.check_robots_compliance(sources)
            report["checks"]["robots_txt"] = robots_result

            if robots_result["status"] == "failed":
                report["overall_status"] = "failed"
                report["issues"].append(robots_result["message"])

        logger.info(
            f"Compliance check complete: {report['overall_status']} "
            f"({len(report['issues'])} issues, {len(report['warnings'])} warnings)"
        )

        return report

    def check_plagiarism(
        self,
        article_content: str,
        sources: List[Dict]
    ) -> Dict:
        """
        Check for plagiarism against source materials

        Args:
            article_content: Generated article text
            sources: Source articles/insights

        Returns:
            Plagiarism check result
        """
        if not self.embeddings:
            logger.warning("No embeddings manager, skipping plagiarism check")
            return {
                "status": "skipped",
                "message": "Embeddings manager not available"
            }

        max_similarity = 0.0
        most_similar_source = None

        # Check against each source
        for source in sources:
            source_text = source.get("text", "")
            if not source_text:
                continue

            # Compute similarity
            similarity = self.embeddings.compute_similarity(
                article_content[:2000],  # Limit for performance
                source_text[:2000]
            )

            if similarity > max_similarity:
                max_similarity = similarity
                most_similar_source = source.get("url", "unknown")

        # Determine status
        if max_similarity > self.plagiarism_threshold:
            status = "failed"
            message = (
                f"Possible plagiarism detected: {max_similarity:.1%} similarity "
                f"to source: {most_similar_source}"
            )
        elif max_similarity > self.plagiarism_threshold * 0.7:
            status = "warning"
            message = (
                f"High similarity detected: {max_similarity:.1%} "
                f"to source: {most_similar_source}"
            )
        else:
            status = "passed"
            message = f"Original content (max similarity: {max_similarity:.1%})"

        return {
            "status": status,
            "max_similarity": max_similarity,
            "similar_source": most_similar_source,
            "threshold": self.plagiarism_threshold,
            "message": message
        }

    def check_source_attribution(self, sources: List[Dict]) -> Dict:
        """
        Verify proper source attribution

        Ensures all sources are tracked and attributable

        Args:
            sources: List of source dictionaries

        Returns:
            Attribution check result
        """
        if not sources:
            return {
                "status": "passed",
                "message": "No sources to attribute",
                "source_count": 0
            }

        # Check each source has required fields
        missing_attribution = []

        for i, source in enumerate(sources):
            if not source.get("url") and not source.get("title"):
                missing_attribution.append(i)

        if missing_attribution:
            return {
                "status": "warning",
                "message": f"Missing attribution for {len(missing_attribution)} sources",
                "source_count": len(sources),
                "missing_indices": missing_attribution
            }

        return {
            "status": "passed",
            "message": f"All {len(sources)} sources properly attributed",
            "source_count": len(sources),
            "sources": [
                {"url": s.get("url"), "title": s.get("title")}
                for s in sources
            ]
        }

    def check_gdpr_compliance(
        self,
        article_content: str,
        sources: List[Dict]
    ) -> Dict:
        """
        Check GDPR compliance

        Verifies:
        - No personal data in content
        - Proper data handling for sources
        - Data retention compliance

        Args:
            article_content: Article text
            sources: Source data

        Returns:
            GDPR compliance result
        """
        warnings = []

        # Simple checks for potential personal data
        # (In production, use more sophisticated PII detection)

        suspicious_patterns = [
            "@",  # Email addresses
            "tel:",  # Phone numbers
            "SSN",  # Social security
        ]

        for pattern in suspicious_patterns:
            if pattern in article_content:
                warnings.append(
                    f"Potential personal data detected: pattern '{pattern}'"
                )

        # Check source data retention
        from datetime import timedelta
        retention_days = 90  # Configurable

        old_sources = []
        for source in sources:
            scraped_at = source.get("scraped_at")
            if scraped_at:
                if isinstance(scraped_at, str):
                    scraped_at = datetime.fromisoformat(scraped_at)

                age = datetime.utcnow() - scraped_at
                if age > timedelta(days=retention_days):
                    old_sources.append(source.get("url", "unknown"))

        if old_sources:
            warnings.append(
                f"{len(old_sources)} sources exceed data retention period"
            )

        if warnings:
            return {
                "status": "warning",
                "message": "GDPR warnings detected",
                "warnings": warnings
            }

        return {
            "status": "passed",
            "message": "GDPR compliant"
        }

    def check_robots_compliance(self, sources: List[Dict]) -> Dict:
        """
        Verify robots.txt compliance for scraped sources

        Args:
            sources: List of scraped articles

        Returns:
            robots.txt compliance result
        """
        # Check if all sources were verified against robots.txt
        unverified = []

        for source in sources:
            if not source.get("robots_verified", False):
                unverified.append(source.get("url", "unknown"))

        if unverified:
            return {
                "status": "failed",
                "message": f"{len(unverified)} sources not verified against robots.txt",
                "unverified_urls": unverified
            }

        return {
            "status": "passed",
            "message": f"All {len(sources)} sources verified against robots.txt"
        }

    def generate_content_hash(self, content: str) -> str:
        """
        Generate SHA-256 hash for content tracking

        Args:
            content: Text content

        Returns:
            Hex digest of SHA-256 hash
        """
        return hashlib.sha256(content.encode()).hexdigest()

    def generate_compliance_report(
        self,
        check_results: List[Dict]
    ) -> Dict:
        """
        Generate summary compliance report

        Args:
            check_results: List of individual check results

        Returns:
            Summary report
        """
        total_checks = len(check_results)
        passed = sum(1 for r in check_results if r["overall_status"] == "passed")
        warnings = sum(1 for r in check_results if r["overall_status"] == "warning")
        failed = sum(1 for r in check_results if r["overall_status"] == "failed")

        return {
            "report_date": datetime.utcnow().isoformat(),
            "total_checks": total_checks,
            "passed": passed,
            "warnings": warnings,
            "failed": failed,
            "pass_rate": (passed / total_checks * 100) if total_checks > 0 else 0,
            "details": check_results
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    checker = ComplianceChecker(plagiarism_threshold=0.3)

    # Test article
    test_article = """
    L'intelligence artificielle transforme le monde des affaires.
    Les entreprises adoptent de plus en plus l'IA pour améliorer
    leur productivité et offrir de meilleurs services à leurs clients.
    """

    # Test sources
    test_sources = [
        {
            "url": "https://example.com/article1",
            "title": "AI in Business",
            "text": "Different text about AI adoption in companies...",
            "scraped_at": datetime.utcnow().isoformat(),
            "robots_verified": True
        }
    ]

    # Run compliance check
    result = checker.check_article_compliance(
        article_content=test_article,
        article_title="L'IA transforme les entreprises",
        sources=test_sources,
        source_type="generated"
    )

    print("\n=== COMPLIANCE CHECK RESULT ===\n")
    print(f"Overall Status: {result['overall_status']}")
    print(f"Content Hash: {result['content_hash']}")
    print(f"\nChecks:")
    for check_name, check_result in result['checks'].items():
        print(f"  {check_name}: {check_result['status']} - {check_result['message']}")

    if result['issues']:
        print(f"\nIssues: {len(result['issues'])}")
        for issue in result['issues']:
            print(f"  - {issue}")

    if result['warnings']:
        print(f"\nWarnings: {len(result['warnings'])}")
        for warning in result['warnings']:
            print(f"  - {warning}")
