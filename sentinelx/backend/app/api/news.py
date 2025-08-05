"""
SentinelX News & Media API
Handles news scraping, social media monitoring, and misinformation detection
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from pydantic import BaseModel, validator, HttpUrl
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, timedelta
import uuid
import json

# Core imports
from app.core.security import get_current_user, require_permission
from app.core.database import get_mysql_session, get_firestore_db
from app.core.exceptions import (
    NewsAPIError, ValidationError, RecordNotFoundError
)
from app.core.logging import APILogger
from app.core.config import settings

# Services
from app.services.news_service import NewsService
from app.services.social_media_service import SocialMediaService
from app.services.misinformation_service import MisinformationService
from app.services.location_service import LocationService
from app.services.cache_service import CacheService

router = APIRouter()
news_service = NewsService()
social_service = SocialMediaService()
misinformation_service = MisinformationService()
location_service = LocationService()
cache_service = CacheService()

# Pydantic models
class NewsArticle(BaseModel):
    id: str
    title: str
    content: str
    summary: Optional[str]
    source: str
    author: Optional[str]
    url: HttpUrl
    published_at: datetime
    location_mentioned: Optional[str]
    location_lat: Optional[float]
    location_lng: Optional[float]
    disaster_type: Optional[str]
    sentiment_score: float
    credibility_score: float
    relevance_score: float
    image_url: Optional[str]
    tags: List[str]
    language: str

class SocialMediaPost(BaseModel):
    id: str
    platform: str
    post_id: str
    content: str
    author: str
    author_verified: bool
    location_lat: Optional[float]
    location_lng: Optional[float]
    hashtags: List[str]
    mentions: List[str]
    engagement_score: int
    disaster_relevance: float
    misinformation_score: float
    posted_at: datetime
    processed_at: datetime
    media_urls: List[str]
    language: str

class MisinformationAnalysis(BaseModel):
    id: str
    content: str
    source: Dict[str, Any]
    classification: str  # 'fake', 'misleading', 'verified', 'opinion'
    confidence: float
    analysis: Dict[str, Any]
    propagation: Dict[str, Any]
    fact_checks: List[Dict[str, Any]]
    corrections: List[Dict[str, Any]]
    timestamp: datetime

class NewsQuery(BaseModel):
    query: Optional[str] = None
    location: Optional[str] = None
    disaster_types: Optional[List[str]] = None
    sources: Optional[List[str]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_credibility: float = 0.0
    language: Optional[str] = None
    limit: int = 50
    
    @validator('limit')
    def validate_limit(cls, v):
        if not (1 <= v <= 100):
            raise ValueError('Limit must be between 1 and 100')
        return v

class SocialMediaQuery(BaseModel):
    platforms: Optional[List[str]] = None
    hashtags: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    location: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    radius: Optional[int] = None
    start_date: Optional[datetime] = None
    verified_only: bool = False
    min_engagement: int = 0
    limit: int = 50

class ContentVerificationRequest(BaseModel):
    content: str
    source_url: Optional[str] = None
    platform: Optional[str] = None
    author: Optional[str] = None
    media_urls: Optional[List[str]] = None
    location: Optional[Dict[str, float]] = None

# News endpoints
@router.get("/articles", response_model=List[NewsArticle])
async def get_news_articles(
    q: Optional[str] = Query(None, description="Search query"),
    location: Optional[str] = Query(None, description="Location filter"),
    disaster_type: Optional[str] = Query(None, description="Disaster type filter"),
    sources: Optional[str] = Query(None, description="Comma-separated source filter"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    min_credibility: float = Query(0.0, ge=0.0, le=1.0, description="Minimum credibility score"),
    language: Optional[str] = Query(None, description="Language code"),
    limit: int = Query(50, ge=1, le=100, description="Number of articles to return"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Search and retrieve news articles"""
    
    try:
        # Build query parameters
        query_params = NewsQuery(
            query=q,
            location=location,
            disaster_types=[disaster_type] if disaster_type else None,
            sources=sources.split(',') if sources else None,
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None,
            min_credibility=min_credibility,
            language=language,
            limit=limit
        )
        
        # Check cache first
        cache_key = f"news:articles:{hash(str(query_params.dict()))}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query database
        async with get_mysql_session() as session:
            # Build dynamic SQL query
            where_conditions = ["processed_at IS NOT NULL"]
            query_values = []
            
            if query_params.query:
                where_conditions.append("(title LIKE %s OR content LIKE %s)")
                search_term = f"%{query_params.query}%"
                query_values.extend([search_term, search_term])
            
            if query_params.location:
                where_conditions.append("location_mentioned LIKE %s")
                query_values.append(f"%{query_params.location}%")
            
            if query_params.disaster_types:
                placeholders = ','.join(['%s'] * len(query_params.disaster_types))
                where_conditions.append(f"disaster_type IN ({placeholders})")
                query_values.extend(query_params.disaster_types)
            
            if query_params.sources:
                placeholders = ','.join(['%s'] * len(query_params.sources))
                where_conditions.append(f"source IN ({placeholders})")
                query_values.extend(query_params.sources)
            
            if query_params.start_date:
                where_conditions.append("published_at >= %s")
                query_values.append(query_params.start_date)
            
            if query_params.end_date:
                where_conditions.append("published_at <= %s")
                query_values.append(query_params.end_date)
            
            if query_params.min_credibility > 0:
                where_conditions.append("credibility_score >= %s")
                query_values.append(query_params.min_credibility)
            
            # Execute query
            sql_query = f"""
                SELECT id, title, content, source, url, published_at, location_mentioned,
                       location_lat, location_lng, disaster_type, sentiment_score,
                       credibility_score, processed_at
                FROM news_articles 
                WHERE {' AND '.join(where_conditions)}
                ORDER BY published_at DESC, credibility_score DESC
                LIMIT %s
            """
            query_values.append(query_params.limit)
            
            result = await session.execute(sql_query, tuple(query_values))
            rows = result.fetchall()
            
            articles = []
            for row in rows:
                # Calculate relevance score based on query match
                relevance_score = await news_service.calculate_relevance_score(
                    row[1], row[2], query_params.query or ""
                )
                
                # Extract tags from content
                tags = await news_service.extract_tags(row[2])
                
                articles.append(NewsArticle(
                    id=str(row[0]),
                    title=row[1],
                    content=row[2][:1000] + "..." if len(row[2]) > 1000 else row[2],  # Truncate long content
                    summary=await news_service.generate_summary(row[2]),
                    source=row[3],
                    author=None,  # Not stored in current schema
                    url=row[4],
                    published_at=row[5],
                    location_mentioned=row[6],
                    location_lat=float(row[7]) if row[7] else None,
                    location_lng=float(row[8]) if row[8] else None,
                    disaster_type=row[9],
                    sentiment_score=float(row[10]) if row[10] else 0.0,
                    credibility_score=float(row[11]) if row[11] else 0.0,
                    relevance_score=relevance_score,
                    image_url=None,  # Not stored in current schema
                    tags=tags,
                    language=query_params.language or 'en'
                ))
            
            # Cache results for 15 minutes
            await cache_service.set(cache_key, [article.dict() for article in articles], ttl=900)
            
            return articles
        
    except Exception as e:
        APILogger.log_error(e, "/news/articles")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve news articles"
        )

@router.get("/social", response_model=List[SocialMediaPost])
async def get_social_media_posts(
    platforms: Optional[str] = Query(None, description="Comma-separated platforms"),
    hashtags: Optional[str] = Query(None, description="Comma-separated hashtags"),
    keywords: Optional[str] = Query(None, description="Comma-separated keywords"),
    location: Optional[str] = Query(None, description="Location name"),
    lat: Optional[float] = Query(None, description="Latitude"),
    lng: Optional[float] = Query(None, description="Longitude"),
    radius: Optional[int] = Query(None, description="Search radius in meters"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    verified_only: bool = Query(False, description="Only verified accounts"),
    min_engagement: int = Query(0, description="Minimum engagement score"),
    limit: int = Query(50, ge=1, le=100, description="Number of posts to return"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get social media posts related to disasters"""
    
    try:
        # Build query parameters
        query_params = SocialMediaQuery(
            platforms=platforms.split(',') if platforms else None,
            hashtags=hashtags.split(',') if hashtags else None,
            keywords=keywords.split(',') if keywords else None,
            location=location,
            lat=lat,
            lng=lng,
            radius=radius,
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            verified_only=verified_only,
            min_engagement=min_engagement,
            limit=limit
        )
        
        # Check cache
        cache_key = f"social:posts:{hash(str(query_params.dict()))}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query database
        async with get_mysql_session() as session:
            # Build dynamic query
            where_conditions = ["processed_at IS NOT NULL"]
            query_values = []
            
            if query_params.platforms:
                placeholders = ','.join(['%s'] * len(query_params.platforms))
                where_conditions.append(f"platform IN ({placeholders})")
                query_values.extend(query_params.platforms)
            
            if query_params.keywords:
                keyword_conditions = []
                for keyword in query_params.keywords:
                    keyword_conditions.append("content LIKE %s")
                    query_values.append(f"%{keyword}%")
                where_conditions.append(f"({' OR '.join(keyword_conditions)})")
            
            if query_params.lat and query_params.lng and query_params.radius:
                # Geospatial query (simplified box query)
                lat_delta = query_params.radius / 111000  # Rough conversion to degrees
                lng_delta = query_params.radius / (111000 * abs(query_params.lat))
                
                where_conditions.extend([
                    "location_lat BETWEEN %s AND %s",
                    "location_lng BETWEEN %s AND %s"
                ])
                query_values.extend([
                    query_params.lat - lat_delta, query_params.lat + lat_delta,
                    query_params.lng - lng_delta, query_params.lng + lng_delta
                ])
            
            if query_params.start_date:
                where_conditions.append("posted_at >= %s")
                query_values.append(query_params.start_date)
            
            if query_params.verified_only:
                where_conditions.append("author_verified = TRUE")
            
            if query_params.min_engagement > 0:
                where_conditions.append("engagement_score >= %s")
                query_values.append(query_params.min_engagement)
            
            # Execute query
            sql_query = f"""
                SELECT id, platform, post_id, content, author, author_verified,
                       location_lat, location_lng, hashtags, engagement_score,
                       disaster_relevance, misinformation_score, posted_at, processed_at
                FROM social_posts 
                WHERE {' AND '.join(where_conditions)}
                ORDER BY posted_at DESC, disaster_relevance DESC
                LIMIT %s
            """
            query_values.append(query_params.limit)
            
            result = await session.execute(sql_query, tuple(query_values))
            rows = result.fetchall()
            
            posts = []
            for row in rows:
                # Parse JSON fields
                hashtags = json.loads(row[8]) if row[8] else []
                
                posts.append(SocialMediaPost(
                    id=str(row[0]),
                    platform=row[1],
                    post_id=row[2],
                    content=row[3],
                    author=row[4],
                    author_verified=bool(row[5]),
                    location_lat=float(row[6]) if row[6] else None,
                    location_lng=float(row[7]) if row[7] else None,
                    hashtags=hashtags,
                    mentions=[],  # Not stored in current schema
                    engagement_score=int(row[9]) if row[9] else 0,
                    disaster_relevance=float(row[10]) if row[10] else 0.0,
                    misinformation_score=float(row[11]) if row[11] else 0.0,
                    posted_at=row[12],
                    processed_at=row[13],
                    media_urls=[],  # Not stored in current schema
                    language='en'  # Default language
                ))
            
            # Cache results for 10 minutes
            await cache_service.set(cache_key, [post.dict() for post in posts], ttl=600)
            
            return posts
        
    except Exception as e:
        APILogger.log_error(e, "/news/social")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve social media posts"
        )

@router.post("/verify", response_model=MisinformationAnalysis)
async def verify_content(
    verification_request: ContentVerificationRequest,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Verify content for misinformation"""
    
    try:
        # Generate unique ID for this verification
        verification_id = str(uuid.uuid4())
        
        # Run misinformation analysis
        analysis = await misinformation_service.analyze_content(
            content=verification_request.content,
            source_url=verification_request.source_url,
            platform=verification_request.platform,
            author=verification_request.author,
            media_urls=verification_request.media_urls or [],
            location=verification_request.location
        )
        
        # Store in Firebase for real-time access
        firestore_db = get_firestore_db()
        
        verification_data = {
            "id": verification_id,
            "content": verification_request.content,
            "source": {
                "url": verification_request.source_url,
                "platform": verification_request.platform,
                "author": verification_request.author,
                "verified": False  # Default
            },
            "classification": {
                "category": analysis.get('classification', 'unknown'),
                "confidence": analysis.get('confidence', 0.0),
                "ml_model": analysis.get('model_used', 'bert-misinformation'),
                "fact_check_sources": analysis.get('fact_check_sources', [])
            },
            "analysis": {
                "sentiment": analysis.get('sentiment', 0.0),
                "emotional_content": analysis.get('emotional_markers', []),
                "linguistic_markers": analysis.get('linguistic_markers', []),
                "image_analysis": analysis.get('image_analysis', {})
            },
            "propagation": {
                "shares": 0,
                "reach": 0,
                "velocity": 0.0,
                "geographic_spread": []
            },
            "related_reports": [],
            "corrections": [],
            "timestamp": datetime.utcnow(),
            "last_analyzed": datetime.utcnow(),
            "verified_by": current_user.get('user_id')
        }
        
        # Store in Firestore
        firestore_db.collection('misinformation').document(verification_id).set(verification_data)
        
        # If high misinformation score, create alert
        if analysis.get('confidence', 0.0) > 0.8 and analysis.get('classification') in ['fake', 'misleading']:
            background_tasks.add_task(
                create_misinformation_alert,
                verification_id,
                verification_request.content[:200],
                analysis.get('confidence', 0.0),
                verification_request.location
            )
        
        return MisinformationAnalysis(
            id=verification_id,
            content=verification_request.content,
            source=verification_data['source'],
            classification=analysis.get('classification', 'unknown'),
            confidence=analysis.get('confidence', 0.0),
            analysis=verification_data['analysis'],
            propagation=verification_data['propagation'],
            fact_checks=analysis.get('fact_checks', []),
            corrections=[],
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        APILogger.log_error(e, "/news/verify")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify content"
        )

@router.get("/trending")
async def get_trending_topics(
    location: Optional[str] = Query(None, description="Location filter"),
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    limit: int = Query(20, ge=1, le=50, description="Number of topics to return"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get trending disaster-related topics"""
    
    try:
        # Check cache
        cache_key = f"news:trending:{location or 'global'}:{hours}:{limit}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        since = datetime.utcnow() - timedelta(hours=hours)
        
        # Get trending topics from news and social media
        trending_data = await news_service.get_trending_topics(
            location=location,
            since=since,
            limit=limit
        )
        
        # Enhance with social media data
        social_trends = await social_service.get_trending_hashtags(
            location=location,
            since=since,
            limit=limit
        )
        
        # Combine and rank
        combined_trends = {
            "news_topics": trending_data.get('topics', []),
            "social_hashtags": social_trends.get('hashtags', []),
            "keywords": trending_data.get('keywords', []),
            "locations": trending_data.get('locations', []),
            "disaster_types": trending_data.get('disaster_types', []),
            "sentiment_analysis": {
                "overall_sentiment": trending_data.get('overall_sentiment', 0.0),
                "panic_indicators": trending_data.get('panic_indicators', []),
                "misinformation_alerts": trending_data.get('misinformation_count', 0)
            },
            "timestamp": datetime.utcnow(),
            "period_hours": hours
        }
        
        # Cache for 30 minutes
        await cache_service.set(cache_key, combined_trends, ttl=1800)
        
        return combined_trends
        
    except Exception as e:
        APILogger.log_error(e, "/news/trending")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get trending topics"
        )

@router.get("/sentiment/{location}")
async def get_location_sentiment(
    location: str,
    radius: int = Query(50000, description="Search radius in meters"),
    hours: int = Query(24, ge=1, le=168, description="Hours to analyze"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get sentiment analysis for a specific location"""
    
    try:
        # Geocode location
        location_data = await location_service.geocode(location)
        if not location_data:
            raise ValidationError(f"Location '{location}' not found")
        
        lat = location_data['lat']
        lng = location_data['lng']
        since = datetime.utcnow() - timedelta(hours=hours)
        
        # Get sentiment from news and social media
        sentiment_analysis = await news_service.analyze_location_sentiment(
            lat=lat,
            lng=lng,
            radius=radius,
            since=since
        )
        
        social_sentiment = await social_service.analyze_location_sentiment(
            lat=lat,
            lng=lng,
            radius=radius,
            since=since
        )
        
        # Combine results
        combined_sentiment = {
            "location": {
                "name": location,
                "coordinates": {"lat": lat, "lng": lng},
                "radius": radius
            },
            "period_hours": hours,
            "overall_sentiment": {
                "score": (sentiment_analysis.get('sentiment', 0.0) + social_sentiment.get('sentiment', 0.0)) / 2,
                "classification": classify_sentiment((sentiment_analysis.get('sentiment', 0.0) + social_sentiment.get('sentiment', 0.0)) / 2)
            },
            "news_sentiment": {
                "score": sentiment_analysis.get('sentiment', 0.0),
                "article_count": sentiment_analysis.get('article_count', 0),
                "credibility_weighted": sentiment_analysis.get('credibility_weighted_sentiment', 0.0)
            },
            "social_sentiment": {
                "score": social_sentiment.get('sentiment', 0.0),
                "post_count": social_sentiment.get('post_count', 0),
                "engagement_weighted": social_sentiment.get('engagement_weighted_sentiment', 0.0)
            },
            "panic_indicators": {
                "keywords": sentiment_analysis.get('panic_keywords', []),
                "intensity": sentiment_analysis.get('panic_intensity', 0.0),
                "trending_concerns": sentiment_analysis.get('trending_concerns', [])
            },
            "misinformation_risk": {
                "score": social_sentiment.get('misinformation_risk', 0.0),
                "flagged_content_count": social_sentiment.get('flagged_content', 0)
            },
            "timestamp": datetime.utcnow()
        }
        
        return combined_sentiment
        
    except Exception as e:
        APILogger.log_error(e, f"/news/sentiment/{location}")
        if isinstance(e, ValidationError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze location sentiment"
        )

@router.post("/scrape", dependencies=[Depends(require_permission("admin_dashboard"))])
async def trigger_news_scraping(
    background_tasks: BackgroundTasks,
    sources: Optional[List[str]] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Manually trigger news scraping (admin only)"""
    
    try:
        # Add scraping tasks to background
        background_tasks.add_task(
            news_service.scrape_news_sources,
            sources=sources
        )
        
        background_tasks.add_task(
            social_service.collect_social_media_data
        )
        
        return {
            "message": "News scraping initiated",
            "sources": sources or "all",
            "initiated_by": current_user.get('user_id'),
            "timestamp": datetime.utcnow()
        }
        
    except Exception as e:
        APILogger.log_error(e, "/news/scrape")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initiate news scraping"
        )

@router.get("/statistics")
async def get_news_statistics(
    hours: int = Query(24, ge=1, le=168, description="Hours to analyze"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get news and social media statistics"""
    
    try:
        since = datetime.utcnow() - timedelta(hours=hours)
        
        async with get_mysql_session() as session:
            # News statistics
            news_stats = await session.execute(
                """
                SELECT 
                    COUNT(*) as total_articles,
                    COUNT(DISTINCT source) as unique_sources,
                    AVG(sentiment_score) as avg_sentiment,
                    AVG(credibility_score) as avg_credibility,
                    disaster_type,
                    COUNT(*) as disaster_count
                FROM news_articles 
                WHERE processed_at >= %s
                GROUP BY disaster_type
                """,
                (since,)
            )
            
            news_rows = news_stats.fetchall()
            
            # Social media statistics
            social_stats = await session.execute(
                """
                SELECT 
                    COUNT(*) as total_posts,
                    COUNT(DISTINCT platform) as platforms,
                    AVG(engagement_score) as avg_engagement,
                    AVG(disaster_relevance) as avg_relevance,
                    AVG(misinformation_score) as avg_misinformation,
                    platform,
                    COUNT(*) as platform_count
                FROM social_posts 
                WHERE processed_at >= %s
                GROUP BY platform
                """,
                (since,)
            )
            
            social_rows = social_stats.fetchall()
            
            return {
                "period_hours": hours,
                "news_statistics": {
                    "total_articles": sum(row[5] for row in news_rows),
                    "unique_sources": len(set(row[1] for row in news_rows)),
                    "average_sentiment": sum(row[2] for row in news_rows if row[2]) / len(news_rows) if news_rows else 0,
                    "average_credibility": sum(row[3] for row in news_rows if row[3]) / len(news_rows) if news_rows else 0,
                    "disaster_breakdown": [
                        {"type": row[4], "count": row[5]}
                        for row in news_rows if row[4]
                    ]
                },
                "social_statistics": {
                    "total_posts": sum(row[6] for row in social_rows),
                    "platforms": len(set(row[5] for row in social_rows)),
                    "average_engagement": sum(row[2] for row in social_rows if row[2]) / len(social_rows) if social_rows else 0,
                    "average_relevance": sum(row[3] for row in social_rows if row[3]) / len(social_rows) if social_rows else 0,
                    "misinformation_risk": sum(row[4] for row in social_rows if row[4]) / len(social_rows) if social_rows else 0,
                    "platform_breakdown": [
                        {"platform": row[5], "count": row[6]}
                        for row in social_rows if row[5]
                    ]
                },
                "timestamp": datetime.utcnow()
            }
        
    except Exception as e:
        APILogger.log_error(e, "/news/statistics")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get news statistics"
        )

# Helper functions
async def create_misinformation_alert(
    verification_id: str,
    content_preview: str,
    confidence: float,
    location: Optional[Dict[str, float]] = None
):
    """Create alert for high-confidence misinformation"""
    try:
        from app.api.alerts import create_alert
        from app.api.alerts import AlertCreate
        
        alert_data = AlertCreate(
            type="misinformation",
            severity="high" if confidence > 0.9 else "medium",
            message=f"Potential misinformation detected: {content_preview}",
            location_lat=location.get('lat', 0.0) if location else 0.0,
            location_lng=location.get('lng', 0.0) if location else 0.0,
            affected_radius=10000,  # 10km default
            source="misinformation_detector",
            confidence=confidence,
            metadata={"verification_id": verification_id}
        )
        
        # This would create an alert through the alert system
        # Implementation depends on alert system integration
        
    except Exception as e:
        APILogger.log_error(e, "create_misinformation_alert")

def classify_sentiment(score: float) -> str:
    """Classify sentiment score into categories"""
    if score > 0.1:
        return "positive"
    elif score < -0.1:
        return "negative"
    else:
        return "neutral"