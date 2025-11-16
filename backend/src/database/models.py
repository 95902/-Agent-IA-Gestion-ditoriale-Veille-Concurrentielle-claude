"""
Database Models - SQLAlchemy ORM Models

Defines database schema for:
- Articles (scraped and generated)
- Competitors
- Topics/Keywords
- Drafts
- Publication history
- Compliance logs
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float,
    ForeignKey, JSON, Table, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all models"""
    pass


# Association tables for many-to-many relationships
article_keywords = Table(
    "article_keywords",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE")),
    Column("keyword_id", Integer, ForeignKey("keywords.id", ondelete="CASCADE")),
)

article_topics = Table(
    "article_topics",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("articles.id", ondelete="CASCADE")),
    Column("topic_id", Integer, ForeignKey("topics.id", ondelete="CASCADE")),
)


class Competitor(Base):
    """Competitor website"""
    __tablename__ = "competitors"

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(500), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium")  # high, medium, low
    domains: Mapped[Optional[str]] = mapped_column(JSON)  # List of thematic domains

    # Scraping config
    scraping_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    crawl_delay: Mapped[Optional[float]] = mapped_column(Float)
    last_scraped: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    articles: Mapped[List["Article"]] = relationship("Article", back_populates="competitor", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Competitor(id={self.id}, name='{self.name}', url='{self.url}')>"


class Article(Base):
    """Article (scraped or generated)"""
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Article metadata
    url: Mapped[Optional[str]] = mapped_column(String(1000), index=True)  # Nullable for generated articles
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text)

    # Source info
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'scraped' or 'generated'
    competitor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("competitors.id"))

    # Content metadata
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    language: Mapped[str] = mapped_column(String(10), default="fr")
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # SHA-256 hash

    # Publishing metadata
    publish_date: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True)
    author: Mapped[Optional[str]] = mapped_column(String(200))

    # SEO metadata
    meta_description: Mapped[Optional[str]] = mapped_column(String(500))
    meta_keywords: Mapped[Optional[str]] = mapped_column(String(500))
    top_image: Mapped[Optional[str]] = mapped_column(String(1000))

    # Analysis results
    reading_level: Mapped[Optional[float]] = mapped_column(Float)
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float)
    quality_score: Mapped[Optional[float]] = mapped_column(Float)

    # Additional data (JSON)
    images: Mapped[Optional[str]] = mapped_column(JSON)  # List of image URLs
    metadata: Mapped[Optional[str]] = mapped_column(JSON)  # Additional metadata

    # Timestamps
    scraped_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    competitor: Mapped[Optional["Competitor"]] = relationship("Competitor", back_populates="articles")
    keywords: Mapped[List["Keyword"]] = relationship("Keyword", secondary=article_keywords, back_populates="articles")
    topics: Mapped[List["Topic"]] = relationship("Topic", secondary=article_topics, back_populates="articles")
    drafts: Mapped[List["Draft"]] = relationship("Draft", back_populates="source_article", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_article_date_source", "publish_date", "source_type"),
        Index("idx_article_competitor_date", "competitor_id", "publish_date"),
    )

    def __repr__(self):
        return f"<Article(id={self.id}, title='{self.title[:50]}...', source='{self.source_type}')>"


class Keyword(Base):
    """Keyword/tag"""
    __tablename__ = "keywords"

    id: Mapped[int] = mapped_column(primary_key=True)
    keyword: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    normalized: Mapped[str] = mapped_column(String(200), index=True)  # Lowercase, stemmed
    frequency: Mapped[int] = mapped_column(Integer, default=1)

    # Timestamps
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    articles: Mapped[List["Article"]] = relationship("Article", secondary=article_keywords, back_populates="keywords")

    def __repr__(self):
        return f"<Keyword(id={self.id}, keyword='{self.keyword}', freq={self.frequency})>"


class Topic(Base):
    """Topic/theme"""
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String(100))

    # Statistics
    article_count: Mapped[int] = mapped_column(Integer, default=0)
    trending_score: Mapped[Optional[float]] = mapped_column(Float)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    articles: Mapped[List["Article"]] = relationship("Article", secondary=article_topics, back_populates="topics")
    drafts: Mapped[List["Draft"]] = relationship("Draft", back_populates="topic")

    def __repr__(self):
        return f"<Topic(id={self.id}, name='{self.name}', articles={self.article_count})>"


class Draft(Base):
    """Generated article draft"""
    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text)

    # Generation metadata
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"))
    source_article_id: Mapped[Optional[int]] = mapped_column(ForeignKey("articles.id"))  # Inspired by

    # Generation params
    llm_model: Mapped[str] = mapped_column(String(100))
    generation_prompt: Mapped[Optional[str]] = mapped_column(Text)
    temperature: Mapped[float] = mapped_column(Float, default=0.7)

    # Quality metrics
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    originality_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, plagiarism check
    quality_score: Mapped[Optional[float]] = mapped_column(Float)

    # Workflow status
    status: Mapped[str] = mapped_column(String(50), default="draft", index=True)  # draft, review, approved, rejected, published

    # Validation
    validated_by: Mapped[Optional[str]] = mapped_column(String(200))
    validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    validation_notes: Mapped[Optional[str]] = mapped_column(Text)

    # Publishing
    published_url: Mapped[Optional[str]] = mapped_column(String(1000))
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Images
    featured_image: Mapped[Optional[str]] = mapped_column(String(1000))
    image_prompt: Mapped[Optional[str]] = mapped_column(Text)

    # Metadata
    metadata: Mapped[Optional[str]] = mapped_column(JSON)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    topic: Mapped[Optional["Topic"]] = relationship("Topic", back_populates="drafts")
    source_article: Mapped[Optional["Article"]] = relationship("Article", back_populates="drafts")
    compliance_logs: Mapped[List["ComplianceLog"]] = relationship("ComplianceLog", back_populates="draft", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_draft_status_date", "status", "created_at"),
    )

    def __repr__(self):
        return f"<Draft(id={self.id}, title='{self.title[:50]}...', status='{self.status}')>"


class ComplianceLog(Base):
    """Compliance and legal tracking"""
    __tablename__ = "compliance_logs"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Related entity
    draft_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drafts.id"))
    article_id: Mapped[Optional[int]] = mapped_column(ForeignKey("articles.id"))

    # Compliance check
    check_type: Mapped[str] = mapped_column(String(100), nullable=False)  # 'plagiarism', 'robots_txt', 'gdpr', etc.
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # 'passed', 'failed', 'warning'

    # Details
    details: Mapped[Optional[str]] = mapped_column(JSON)
    message: Mapped[Optional[str]] = mapped_column(Text)

    # Source tracking
    source_urls: Mapped[Optional[str]] = mapped_column(JSON)  # URLs used as inspiration
    similarity_scores: Mapped[Optional[str]] = mapped_column(JSON)  # Similarity to sources

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    draft: Mapped[Optional["Draft"]] = relationship("Draft", back_populates="compliance_logs")

    def __repr__(self):
        return f"<ComplianceLog(id={self.id}, type='{self.check_type}', status='{self.status}')>"


class ClientProfile(Base):
    """Client site profile (singleton)"""
    __tablename__ = "client_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Client info
    site_url: Mapped[str] = mapped_column(String(500), nullable=False)
    site_name: Mapped[str] = mapped_column(String(200))

    # Editorial profile
    domains: Mapped[Optional[str]] = mapped_column(JSON)  # Thematic domains
    writing_style: Mapped[Optional[str]] = mapped_column(JSON)  # Style metrics
    keywords: Mapped[Optional[str]] = mapped_column(JSON)  # Top keywords

    # Publication patterns
    publication_frequency: Mapped[Optional[str]] = mapped_column(JSON)
    content_formats: Mapped[Optional[str]] = mapped_column(JSON)

    # Analysis metadata
    total_articles_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    last_analyzed: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<ClientProfile(site_name='{self.site_name}', url='{self.site_url}')>"


# Example: Create all tables
if __name__ == "__main__":
    from sqlalchemy import create_engine

    # Create engine (SQLite for this example)
    engine = create_engine("sqlite:///editorial.db", echo=True)

    # Create all tables
    Base.metadata.create_all(engine)

    print("\n✅ Database tables created successfully!")
    print("\nTables:")
    for table_name in Base.metadata.tables.keys():
        print(f"  - {table_name}")
