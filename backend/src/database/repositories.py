"""
Data Repositories - Data access layer

Provides repository pattern for database operations:
- Competitor repository
- Article repository
- Draft repository
- Compliance log repository
"""

from typing import List, Optional, Dict
from datetime import datetime, timedelta
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.orm import Session, joinedload

from .models import (
    Competitor, Article, Keyword, Topic, Draft,
    ComplianceLog, ClientProfile, article_keywords, article_topics
)

import logging

logger = logging.getLogger(__name__)


class CompetitorRepository:
    """Repository for Competitor operations"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, **kwargs) -> Competitor:
        """Create new competitor"""
        competitor = Competitor(**kwargs)
        self.session.add(competitor)
        self.session.commit()
        self.session.refresh(competitor)
        logger.info(f"Created competitor: {competitor.name}")
        return competitor

    def get_by_id(self, competitor_id: int) -> Optional[Competitor]:
        """Get competitor by ID"""
        return self.session.get(Competitor, competitor_id)

    def get_by_url(self, url: str) -> Optional[Competitor]:
        """Get competitor by URL"""
        stmt = select(Competitor).where(Competitor.url == url)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_all(self, active_only: bool = False) -> List[Competitor]:
        """Get all competitors"""
        stmt = select(Competitor)
        if active_only:
            stmt = stmt.where(Competitor.active == True)
        return list(self.session.execute(stmt).scalars().all())

    def get_by_priority(self, priority: str) -> List[Competitor]:
        """Get competitors by priority"""
        stmt = select(Competitor).where(Competitor.priority == priority)
        return list(self.session.execute(stmt).scalars().all())

    def update(self, competitor_id: int, **kwargs) -> Optional[Competitor]:
        """Update competitor"""
        competitor = self.get_by_id(competitor_id)
        if competitor:
            for key, value in kwargs.items():
                if hasattr(competitor, key):
                    setattr(competitor, key, value)
            competitor.updated_at = datetime.utcnow()
            self.session.commit()
            logger.info(f"Updated competitor: {competitor.name}")
        return competitor

    def delete(self, competitor_id: int) -> bool:
        """Delete competitor"""
        competitor = self.get_by_id(competitor_id)
        if competitor:
            self.session.delete(competitor)
            self.session.commit()
            logger.info(f"Deleted competitor: {competitor.name}")
            return True
        return False


class ArticleRepository:
    """Repository for Article operations"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, **kwargs) -> Article:
        """Create new article"""
        # Handle keywords and topics
        keywords_data = kwargs.pop("keywords", [])
        topics_data = kwargs.pop("topics", [])

        article = Article(**kwargs)

        # Add keywords
        for kw_text in keywords_data:
            keyword = self._get_or_create_keyword(kw_text)
            article.keywords.append(keyword)

        # Add topics
        for topic_name in topics_data:
            topic = self._get_or_create_topic(topic_name)
            article.topics.append(topic)
            topic.article_count += 1

        self.session.add(article)
        self.session.commit()
        self.session.refresh(article)

        logger.info(f"Created article: {article.title[:50]}")
        return article

    def get_by_id(self, article_id: int) -> Optional[Article]:
        """Get article by ID with related data"""
        stmt = select(Article).where(Article.id == article_id).options(
            joinedload(Article.keywords),
            joinedload(Article.topics),
            joinedload(Article.competitor)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_hash(self, content_hash: str) -> Optional[Article]:
        """Get article by content hash (check for duplicates)"""
        stmt = select(Article).where(Article.content_hash == content_hash)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_competitor(
        self,
        competitor_id: int,
        limit: int = 100,
        offset: int = 0
    ) -> List[Article]:
        """Get articles by competitor"""
        stmt = (
            select(Article)
            .where(Article.competitor_id == competitor_id)
            .order_by(desc(Article.publish_date))
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_recent(
        self,
        days: int = 30,
        source_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Article]:
        """Get recent articles"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        stmt = select(Article).where(Article.publish_date >= cutoff_date)

        if source_type:
            stmt = stmt.where(Article.source_type == source_type)

        stmt = stmt.order_by(desc(Article.publish_date)).limit(limit)

        return list(self.session.execute(stmt).scalars().all())

    def search(
        self,
        query: str,
        limit: int = 50
    ) -> List[Article]:
        """Search articles by title or text"""
        stmt = (
            select(Article)
            .where(
                or_(
                    Article.title.ilike(f"%{query}%"),
                    Article.text.ilike(f"%{query}%")
                )
            )
            .limit(limit)
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_by_topic(self, topic_id: int, limit: int = 50) -> List[Article]:
        """Get articles by topic"""
        stmt = (
            select(Article)
            .join(article_topics)
            .where(article_topics.c.topic_id == topic_id)
            .limit(limit)
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_statistics(self) -> Dict:
        """Get article statistics"""
        total = self.session.query(func.count(Article.id)).scalar()
        scraped = self.session.query(func.count(Article.id)).filter(
            Article.source_type == "scraped"
        ).scalar()
        generated = self.session.query(func.count(Article.id)).filter(
            Article.source_type == "generated"
        ).scalar()

        return {
            "total": total,
            "scraped": scraped,
            "generated": generated,
            "avg_word_count": self.session.query(func.avg(Article.word_count)).scalar() or 0
        }

    def _get_or_create_keyword(self, keyword_text: str) -> Keyword:
        """Get existing keyword or create new one"""
        normalized = keyword_text.lower().strip()

        stmt = select(Keyword).where(Keyword.normalized == normalized)
        keyword = self.session.execute(stmt).scalar_one_or_none()

        if not keyword:
            keyword = Keyword(
                keyword=keyword_text,
                normalized=normalized,
                frequency=1
            )
            self.session.add(keyword)
        else:
            keyword.frequency += 1
            keyword.last_seen = datetime.utcnow()

        return keyword

    def _get_or_create_topic(self, topic_name: str) -> Topic:
        """Get existing topic or create new one"""
        stmt = select(Topic).where(Topic.name == topic_name)
        topic = self.session.execute(stmt).scalar_one_or_none()

        if not topic:
            topic = Topic(name=topic_name)
            self.session.add(topic)

        return topic


class DraftRepository:
    """Repository for Draft operations"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, **kwargs) -> Draft:
        """Create new draft"""
        draft = Draft(**kwargs)
        self.session.add(draft)
        self.session.commit()
        self.session.refresh(draft)
        logger.info(f"Created draft: {draft.title[:50]}")
        return draft

    def get_by_id(self, draft_id: int) -> Optional[Draft]:
        """Get draft by ID"""
        stmt = select(Draft).where(Draft.id == draft_id).options(
            joinedload(Draft.topic),
            joinedload(Draft.source_article)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_status(
        self,
        status: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Draft]:
        """Get drafts by status"""
        stmt = (
            select(Draft)
            .where(Draft.status == status)
            .order_by(desc(Draft.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_pending_review(self) -> List[Draft]:
        """Get drafts pending review"""
        return self.get_by_status("review")

    def get_approved(self, limit: int = 50) -> List[Draft]:
        """Get approved drafts"""
        return self.get_by_status("approved", limit=limit)

    def update_status(
        self,
        draft_id: int,
        status: str,
        validated_by: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Optional[Draft]:
        """Update draft status"""
        draft = self.get_by_id(draft_id)
        if draft:
            draft.status = status
            if validated_by:
                draft.validated_by = validated_by
                draft.validated_at = datetime.utcnow()
            if notes:
                draft.validation_notes = notes
            draft.updated_at = datetime.utcnow()
            self.session.commit()
            logger.info(f"Updated draft {draft_id} status to {status}")
        return draft

    def mark_published(
        self,
        draft_id: int,
        published_url: str
    ) -> Optional[Draft]:
        """Mark draft as published"""
        draft = self.get_by_id(draft_id)
        if draft:
            draft.status = "published"
            draft.published_url = published_url
            draft.published_at = datetime.utcnow()
            draft.updated_at = datetime.utcnow()
            self.session.commit()
            logger.info(f"Marked draft {draft_id} as published")
        return draft

    def get_statistics(self) -> Dict:
        """Get draft statistics"""
        total = self.session.query(func.count(Draft.id)).scalar()

        status_counts = {}
        statuses = ["draft", "review", "approved", "rejected", "published"]

        for status in statuses:
            count = self.session.query(func.count(Draft.id)).filter(
                Draft.status == status
            ).scalar()
            status_counts[status] = count

        return {
            "total": total,
            "by_status": status_counts
        }


class ComplianceLogRepository:
    """Repository for ComplianceLog operations"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, **kwargs) -> ComplianceLog:
        """Create compliance log entry"""
        log = ComplianceLog(**kwargs)
        self.session.add(log)
        self.session.commit()
        self.session.refresh(log)
        return log

    def get_by_draft(self, draft_id: int) -> List[ComplianceLog]:
        """Get all compliance logs for a draft"""
        stmt = (
            select(ComplianceLog)
            .where(ComplianceLog.draft_id == draft_id)
            .order_by(desc(ComplianceLog.created_at))
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_failed_checks(self, days: int = 7) -> List[ComplianceLog]:
        """Get failed compliance checks"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        stmt = (
            select(ComplianceLog)
            .where(
                and_(
                    ComplianceLog.status == "failed",
                    ComplianceLog.created_at >= cutoff_date
                )
            )
        )
        return list(self.session.execute(stmt).scalars().all())


class ClientProfileRepository:
    """Repository for ClientProfile operations"""

    def __init__(self, session: Session):
        self.session = session

    def get_or_create(self, site_url: str) -> ClientProfile:
        """Get or create client profile (singleton per site)"""
        stmt = select(ClientProfile).where(ClientProfile.site_url == site_url)
        profile = self.session.execute(stmt).scalar_one_or_none()

        if not profile:
            profile = ClientProfile(site_url=site_url)
            self.session.add(profile)
            self.session.commit()
            self.session.refresh(profile)
            logger.info(f"Created client profile for {site_url}")

        return profile

    def update_profile(self, site_url: str, **kwargs) -> ClientProfile:
        """Update client profile"""
        profile = self.get_or_create(site_url)

        for key, value in kwargs.items():
            if hasattr(profile, key):
                setattr(profile, key, value)

        profile.updated_at = datetime.utcnow()
        self.session.commit()

        logger.info(f"Updated client profile for {site_url}")
        return profile


# Example usage
if __name__ == "__main__":
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from .models import Base

    # Create engine and session
    engine = create_engine("sqlite:///editorial.db")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    session = SessionLocal()

    # Test repositories
    comp_repo = CompetitorRepository(session)
    article_repo = ArticleRepository(session)
    draft_repo = DraftRepository(session)

    print("=== TESTING REPOSITORIES ===\n")

    # Create competitor
    competitor = comp_repo.create(
        url="https://example.com",
        name="Example Blog",
        priority="high",
        active=True
    )
    print(f"Created: {competitor}")

    # Create article
    article = article_repo.create(
        url="https://example.com/article-1",
        title="Sample Article",
        text="This is a sample article text.",
        source_type="scraped",
        competitor_id=competitor.id,
        word_count=100,
        content_hash="abc123",
        keywords=["AI", "technology"],
        topics=["Technology"]
    )
    print(f"Created: {article}")

    # Get statistics
    stats = article_repo.get_statistics()
    print(f"\nArticle Statistics: {stats}")

    draft_stats = draft_repo.get_statistics()
    print(f"Draft Statistics: {draft_stats}")

    session.close()
