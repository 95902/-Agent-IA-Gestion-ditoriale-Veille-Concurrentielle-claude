"""
FastAPI Main Application - Editorial AI Agent API

Provides REST API for:
- Competitor management
- Content scraping
- Article generation
- Draft management
- Compliance checking
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from ..database.models import Base
from ..database.repositories import (
    CompetitorRepository,
    ArticleRepository,
    DraftRepository,
    ComplianceLogRepository,
    ClientProfileRepository
)
from ..utils.config import config
from ..utils.logger import logger

# Initialize FastAPI app
app = FastAPI(
    title="Editorial AI Agent API",
    description="100% Local AI Agent for Editorial Management & Competitive Intelligence",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
engine = create_engine(config.DATABASE_URL, echo=config.DEBUG)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


# Dependency to get DB session
def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================

class CompetitorCreate(BaseModel):
    url: str
    name: str
    description: Optional[str] = None
    priority: str = "medium"
    domains: Optional[List[str]] = None


class CompetitorResponse(BaseModel):
    id: int
    url: str
    name: str
    active: bool
    priority: str
    article_count: int = 0
    last_scraped: Optional[datetime] = None

    class Config:
        from_attributes = True


class ScrapeRequest(BaseModel):
    competitor_id: int
    max_articles: int = 50
    days_back: int = 90


class ArticleResponse(BaseModel):
    id: int
    title: str
    url: Optional[str]
    word_count: int
    source_type: str
    publish_date: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class GenerateArticleRequest(BaseModel):
    topic: str
    target_length: int = 1200
    use_competitor_insights: bool = True
    max_insights: int = 5


class DraftResponse(BaseModel):
    id: int
    title: str
    word_count: int
    status: str
    originality_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class DraftStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(draft|review|approved|rejected|published)$")
    validated_by: Optional[str] = None
    notes: Optional[str] = None


# ============================================
# API ROUTES
# ============================================

@app.get("/")
async def root():
    """API root - health check"""
    return {
        "name": "Editorial AI Agent API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.utcnow().isoformat()
    }


# ========== COMPETITORS ==========

@app.post("/api/competitors", response_model=CompetitorResponse, status_code=status.HTTP_201_CREATED)
async def create_competitor(
    competitor: CompetitorCreate,
    db: Session = Depends(get_db)
):
    """Create new competitor"""
    repo = CompetitorRepository(db)

    # Check if already exists
    existing = repo.get_by_url(competitor.url)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Competitor with URL {competitor.url} already exists"
        )

    new_competitor = repo.create(**competitor.dict())

    return CompetitorResponse(
        id=new_competitor.id,
        url=new_competitor.url,
        name=new_competitor.name,
        active=new_competitor.active,
        priority=new_competitor.priority,
        article_count=0,
        last_scraped=new_competitor.last_scraped
    )


@app.get("/api/competitors", response_model=List[CompetitorResponse])
async def list_competitors(
    active_only: bool = False,
    db: Session = Depends(get_db)
):
    """List all competitors"""
    repo = CompetitorRepository(db)
    competitors = repo.get_all(active_only=active_only)

    return [
        CompetitorResponse(
            id=c.id,
            url=c.url,
            name=c.name,
            active=c.active,
            priority=c.priority,
            article_count=len(c.articles),
            last_scraped=c.last_scraped
        )
        for c in competitors
    ]


@app.get("/api/competitors/{competitor_id}", response_model=CompetitorResponse)
async def get_competitor(
    competitor_id: int,
    db: Session = Depends(get_db)
):
    """Get competitor by ID"""
    repo = CompetitorRepository(db)
    competitor = repo.get_by_id(competitor_id)

    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    return CompetitorResponse(
        id=competitor.id,
        url=competitor.url,
        name=competitor.name,
        active=competitor.active,
        priority=competitor.priority,
        article_count=len(competitor.articles),
        last_scraped=competitor.last_scraped
    )


@app.delete("/api/competitors/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_competitor(
    competitor_id: int,
    db: Session = Depends(get_db)
):
    """Delete competitor"""
    repo = CompetitorRepository(db)
    success = repo.delete(competitor_id)

    if not success:
        raise HTTPException(status_code=404, detail="Competitor not found")

    return None


# ========== SCRAPING ==========

@app.post("/api/scrape")
async def scrape_competitor(
    request: ScrapeRequest,
    db: Session = Depends(get_db)
):
    """
    Scrape articles from competitor

    Note: This endpoint triggers async scraping
    In production, use Celery task queue
    """
    from ..scraping.content_scraper import ContentScraper

    comp_repo = CompetitorRepository(db)
    article_repo = ArticleRepository(db)

    # Get competitor
    competitor = comp_repo.get_by_id(request.competitor_id)
    if not competitor:
        raise HTTPException(status_code=404, detail="Competitor not found")

    # Initialize scraper
    scraper = ContentScraper()

    try:
        # Scrape articles
        articles = scraper.scrape_competitor_articles(
            competitor.url,
            max_articles=request.max_articles,
            days_back=request.days_back
        )

        # Save to database
        saved_count = 0
        for article_data in articles:
            # Check for duplicates
            existing = article_repo.get_by_hash(article_data["content_hash"])
            if not existing:
                article_repo.create(
                    url=article_data["url"],
                    title=article_data["title"],
                    text=article_data["text"],
                    summary=article_data.get("summary", ""),
                    source_type="scraped",
                    competitor_id=competitor.id,
                    word_count=article_data["word_count"],
                    content_hash=article_data["content_hash"],
                    publish_date=article_data.get("publish_date"),
                    author=article_data.get("authors", [None])[0] if article_data.get("authors") else None,
                    meta_description=article_data.get("meta_description"),
                    top_image=article_data.get("top_image"),
                    images=article_data.get("images", []),
                    keywords=article_data.get("keywords", []),
                    scraped_at=article_data["scraped_at"]
                )
                saved_count += 1

        # Update competitor last_scraped
        comp_repo.update(competitor.id, last_scraped=datetime.utcnow())

        return {
            "status": "success",
            "competitor": competitor.name,
            "articles_scraped": len(articles),
            "articles_saved": saved_count,
            "duplicates_skipped": len(articles) - saved_count
        }

    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========== ARTICLES ==========

@app.get("/api/articles", response_model=List[ArticleResponse])
async def list_articles(
    source_type: Optional[str] = None,
    competitor_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List articles"""
    repo = ArticleRepository(db)

    if competitor_id:
        articles = repo.get_by_competitor(competitor_id, limit=limit, offset=offset)
    elif source_type:
        articles = repo.get_recent(days=365, source_type=source_type, limit=limit)
    else:
        articles = repo.get_recent(days=365, limit=limit)

    return [
        ArticleResponse(
            id=a.id,
            title=a.title,
            url=a.url,
            word_count=a.word_count,
            source_type=a.source_type,
            publish_date=a.publish_date,
            created_at=a.created_at
        )
        for a in articles
    ]


@app.get("/api/articles/statistics")
async def get_article_statistics(db: Session = Depends(get_db)):
    """Get article statistics"""
    repo = ArticleRepository(db)
    return repo.get_statistics()


# ========== DRAFTS ==========

@app.get("/api/drafts", response_model=List[DraftResponse])
async def list_drafts(
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List drafts"""
    repo = DraftRepository(db)

    if status:
        drafts = repo.get_by_status(status, limit=limit)
    else:
        drafts = repo.get_by_status("draft", limit=limit)

    return [
        DraftResponse(
            id=d.id,
            title=d.title,
            word_count=d.word_count,
            status=d.status,
            originality_score=d.originality_score,
            created_at=d.created_at
        )
        for d in drafts
    ]


@app.get("/api/drafts/{draft_id}")
async def get_draft(
    draft_id: int,
    db: Session = Depends(get_db)
):
    """Get draft by ID"""
    repo = DraftRepository(db)
    draft = repo.get_by_id(draft_id)

    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    return {
        "id": draft.id,
        "title": draft.title,
        "content": draft.content,
        "summary": draft.summary,
        "word_count": draft.word_count,
        "status": draft.status,
        "originality_score": draft.originality_score,
        "quality_score": draft.quality_score,
        "llm_model": draft.llm_model,
        "created_at": draft.created_at
    }


@app.patch("/api/drafts/{draft_id}/status")
async def update_draft_status(
    draft_id: int,
    update: DraftStatusUpdate,
    db: Session = Depends(get_db)
):
    """Update draft status"""
    repo = DraftRepository(db)

    draft = repo.update_status(
        draft_id=draft_id,
        status=update.status,
        validated_by=update.validated_by,
        notes=update.notes
    )

    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    return {
        "id": draft.id,
        "status": draft.status,
        "validated_by": draft.validated_by,
        "validated_at": draft.validated_at
    }


@app.get("/api/drafts/statistics")
async def get_draft_statistics(db: Session = Depends(get_db)):
    """Get draft statistics"""
    repo = DraftRepository(db)
    return repo.get_statistics()


# ========== CLIENT PROFILE ==========

@app.get("/api/client/profile")
async def get_client_profile(
    db: Session = Depends(get_db)
):
    """Get client profile"""
    repo = ClientProfileRepository(db)

    # For now, use a default URL (would be configured)
    profile = repo.get_or_create(site_url=config.get("CLIENT_SITE_URL", "https://client-site.com"))

    return {
        "id": profile.id,
        "site_url": profile.site_url,
        "site_name": profile.site_name,
        "domains": profile.domains,
        "writing_style": profile.writing_style,
        "keywords": profile.keywords,
        "publication_frequency": profile.publication_frequency,
        "last_analyzed": profile.last_analyzed
    }


# ========== ERROR HANDLERS ==========

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


# ========== STARTUP/SHUTDOWN ==========

@app.on_event("startup")
async def startup_event():
    """Startup tasks"""
    logger.info("🚀 Editorial AI Agent API starting...")
    logger.info(f"Environment: {config.APP_ENV}")
    logger.info(f"Database: {config.DATABASE_URL}")


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown tasks"""
    logger.info("👋 Editorial AI Agent API shutting down...")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=config.DEBUG,
        log_level=config.LOG_LEVEL.lower()
    )
