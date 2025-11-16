"""
Competitor Finder - Discover relevant competitor websites

This module helps identify competitor websites based on:
- Similar thematic domains
- Shared keywords
- Industry classification
- Manual configuration
"""

from typing import List, Dict, Optional
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class CompetitorFinder:
    """
    Finds and manages competitor websites

    In a production system, this could use:
    - SEO tools APIs (Ahrefs, SEMrush) - but we want 100% local
    - Web search APIs - requires external service
    - Manual configuration - fully local and controllable

    For this local version, we focus on manual configuration
    with validation and management features.

    Example:
        >>> finder = CompetitorFinder()
        >>> finder.add_competitor(
        ...     "https://competitor.com",
        ...     domains=["tech", "ai"],
        ...     priority="high"
        ... )
        >>> competitors = finder.get_active_competitors()
    """

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize CompetitorFinder

        Args:
            config_file: Optional path to competitors config file
        """
        self.competitors: Dict[str, Dict] = {}
        self.config_file = config_file

        logger.info("CompetitorFinder initialized")

    def add_competitor(
        self,
        url: str,
        name: Optional[str] = None,
        domains: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None,
        priority: str = "medium",
        active: bool = True,
        notes: str = ""
    ) -> bool:
        """
        Add a competitor to track

        Args:
            url: Competitor website URL
            name: Display name (optional)
            domains: Thematic domains they cover
            keywords: Relevant keywords
            priority: Priority level (high, medium, low)
            active: Whether to actively scrape
            notes: Additional notes

        Returns:
            True if added successfully
        """
        try:
            # Parse and normalize URL
            parsed = urlparse(url)
            normalized_url = f"{parsed.scheme}://{parsed.netloc}"

            # Extract name from URL if not provided
            if not name:
                name = parsed.netloc.replace("www.", "")

            # Create competitor entry
            competitor_data = {
                "url": normalized_url,
                "name": name,
                "domains": domains or [],
                "keywords": keywords or [],
                "priority": priority,
                "active": active,
                "notes": notes,
                "added_date": None,  # Would use datetime in real implementation
                "last_scraped": None,
                "article_count": 0
            }

            self.competitors[normalized_url] = competitor_data

            logger.info(f"Added competitor: {name} ({normalized_url})")

            return True

        except Exception as e:
            logger.error(f"Failed to add competitor {url}: {e}")
            return False

    def remove_competitor(self, url: str) -> bool:
        """
        Remove a competitor

        Args:
            url: Competitor URL

        Returns:
            True if removed
        """
        normalized_url = self._normalize_url(url)

        if normalized_url in self.competitors:
            del self.competitors[normalized_url]
            logger.info(f"Removed competitor: {normalized_url}")
            return True

        return False

    def get_competitor(self, url: str) -> Optional[Dict]:
        """
        Get competitor data

        Args:
            url: Competitor URL

        Returns:
            Competitor data or None
        """
        normalized_url = self._normalize_url(url)
        return self.competitors.get(normalized_url)

    def get_active_competitors(self) -> List[Dict]:
        """
        Get all active competitors

        Returns:
            List of active competitor dictionaries
        """
        return [
            comp for comp in self.competitors.values()
            if comp.get("active", True)
        ]

    def get_competitors_by_domain(self, domain: str) -> List[Dict]:
        """
        Get competitors that cover a specific domain

        Args:
            domain: Thematic domain (e.g., "tech", "marketing")

        Returns:
            List of matching competitors
        """
        return [
            comp for comp in self.competitors.values()
            if domain.lower() in [d.lower() for d in comp.get("domains", [])]
        ]

    def get_competitors_by_priority(self, priority: str) -> List[Dict]:
        """
        Get competitors by priority level

        Args:
            priority: Priority level (high, medium, low)

        Returns:
            List of competitors
        """
        return [
            comp for comp in self.competitors.values()
            if comp.get("priority", "").lower() == priority.lower()
        ]

    def update_competitor(
        self,
        url: str,
        **updates
    ) -> bool:
        """
        Update competitor data

        Args:
            url: Competitor URL
            **updates: Fields to update

        Returns:
            True if updated
        """
        normalized_url = self._normalize_url(url)

        if normalized_url not in self.competitors:
            logger.warning(f"Competitor not found: {url}")
            return False

        # Update fields
        for key, value in updates.items():
            if key in self.competitors[normalized_url]:
                self.competitors[normalized_url][key] = value

        logger.info(f"Updated competitor: {normalized_url}")

        return True

    def set_active(self, url: str, active: bool) -> bool:
        """
        Activate or deactivate a competitor

        Args:
            url: Competitor URL
            active: Active state

        Returns:
            True if updated
        """
        return self.update_competitor(url, active=active)

    def get_all_competitors(self) -> List[Dict]:
        """
        Get all competitors (active and inactive)

        Returns:
            List of all competitors
        """
        return list(self.competitors.values())

    def get_statistics(self) -> Dict:
        """
        Get statistics about tracked competitors

        Returns:
            Statistics dictionary
        """
        total = len(self.competitors)
        active = len(self.get_active_competitors())
        inactive = total - active

        priorities = {}
        for comp in self.competitors.values():
            priority = comp.get("priority", "medium")
            priorities[priority] = priorities.get(priority, 0) + 1

        domains = {}
        for comp in self.competitors.values():
            for domain in comp.get("domains", []):
                domains[domain] = domains.get(domain, 0) + 1

        return {
            "total_competitors": total,
            "active": active,
            "inactive": inactive,
            "by_priority": priorities,
            "by_domain": domains
        }

    def suggest_competitors_from_keywords(
        self,
        client_keywords: List[str],
        min_match: int = 3
    ) -> List[Dict]:
        """
        Suggest competitors based on keyword overlap

        Args:
            client_keywords: Client's keywords
            min_match: Minimum keyword matches required

        Returns:
            List of suggested competitors
        """
        suggestions = []

        for comp in self.competitors.values():
            comp_keywords = comp.get("keywords", [])

            # Count keyword overlap
            overlap = len(
                set(k.lower() for k in client_keywords) &
                set(k.lower() for k in comp_keywords)
            )

            if overlap >= min_match:
                suggestions.append({
                    **comp,
                    "keyword_overlap": overlap
                })

        # Sort by overlap
        suggestions.sort(key=lambda x: x["keyword_overlap"], reverse=True)

        return suggestions

    def export_to_dict(self) -> Dict:
        """
        Export competitors to dictionary (for JSON export)

        Returns:
            Competitors dictionary
        """
        return {
            "competitors": list(self.competitors.values()),
            "statistics": self.get_statistics()
        }

    def import_from_dict(self, data: Dict) -> int:
        """
        Import competitors from dictionary (for JSON import)

        Args:
            data: Dictionary with competitors data

        Returns:
            Number of competitors imported
        """
        count = 0

        for comp in data.get("competitors", []):
            if self.add_competitor(
                url=comp["url"],
                name=comp.get("name"),
                domains=comp.get("domains"),
                keywords=comp.get("keywords"),
                priority=comp.get("priority", "medium"),
                active=comp.get("active", True),
                notes=comp.get("notes", "")
            ):
                count += 1

        logger.info(f"Imported {count} competitors")

        return count

    def _normalize_url(self, url: str) -> str:
        """Normalize URL to base domain"""
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}"
        except:
            return url

    def add_default_competitors(self, industry: str = "tech"):
        """
        Add some default competitors based on industry

        This is a helper for getting started quickly.
        In production, users would configure their own competitors.

        Args:
            industry: Industry type
        """
        # Example competitors (users should replace with their actual competitors)
        default_competitors = {
            "tech": [
                {
                    "url": "https://techcrunch.com",
                    "name": "TechCrunch",
                    "domains": ["tech", "startups", "innovation"],
                    "priority": "high"
                },
                {
                    "url": "https://www.theverge.com",
                    "name": "The Verge",
                    "domains": ["tech", "gadgets", "reviews"],
                    "priority": "high"
                },
            ],
            "marketing": [
                {
                    "url": "https://www.hubspot.com/blog",
                    "name": "HubSpot Blog",
                    "domains": ["marketing", "sales", "CRM"],
                    "priority": "high"
                },
            ]
        }

        competitors_to_add = default_competitors.get(industry, [])

        for comp in competitors_to_add:
            self.add_competitor(**comp)

        logger.info(f"Added {len(competitors_to_add)} default {industry} competitors")


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Create finder
    finder = CompetitorFinder()

    # Add competitors manually
    finder.add_competitor(
        url="https://competitor1.com",
        name="Competitor 1",
        domains=["tech", "AI"],
        keywords=["artificial intelligence", "machine learning"],
        priority="high"
    )

    finder.add_competitor(
        url="https://competitor2.com",
        name="Competitor 2",
        domains=["tech", "blockchain"],
        keywords=["blockchain", "crypto"],
        priority="medium"
    )

    # Or add defaults
    finder.add_default_competitors("tech")

    # Get active competitors
    print("\n=== ACTIVE COMPETITORS ===")
    for comp in finder.get_active_competitors():
        print(f"\n{comp['name']} ({comp['url']})")
        print(f"  Domains: {', '.join(comp['domains'])}")
        print(f"  Priority: {comp['priority']}")

    # Get statistics
    print("\n=== STATISTICS ===")
    stats = finder.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")

    # Export
    export_data = finder.export_to_dict()
    print(f"\nExported {len(export_data['competitors'])} competitors")
