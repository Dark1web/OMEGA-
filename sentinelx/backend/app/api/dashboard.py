"""
SentinelX Dashboard API
Provides analytics, metrics, and dashboard data
"""

from fastapi import APIRouter, Depends, HTTPException, status, Response
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, timedelta
import json

# Core imports
from app.core.config import settings
from app.core.security import get_current_user
from app.core.database import get_mysql_session, get_supabase_client
from app.core.exceptions import ValidationError, PermissionDeniedError
from app.core.logging import APILogger

# Models
from app.models.user import User

router = APIRouter()
logger = APILogger(__name__)

# Pydantic models
class DateRange(BaseModel):
    start_date: datetime
    end_date: datetime
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v

class DashboardMetrics(BaseModel):
    total_users: int
    active_users_24h: int
    total_reports: int
    verified_reports: int
    active_alerts: int
    critical_alerts: int
    weather_stations: int
    ml_predictions_today: int
    system_health: Dict[str, Any]

class DisasterStats(BaseModel):
    total_disasters: int
    by_type: Dict[str, int]
    by_severity: Dict[str, int]
    by_region: Dict[str, int]
    trend_data: List[Dict[str, Any]]
    prediction_accuracy: float

class UserActivityStats(BaseModel):
    new_registrations: List[Dict[str, Any]]
    daily_active_users: List[Dict[str, Any]]
    user_engagement: Dict[str, float]
    top_regions: List[Dict[str, Any]]
    device_breakdown: Dict[str, int]

class ReportAnalytics(BaseModel):
    total_reports: int
    verification_rate: float
    average_response_time: float  # hours
    reports_by_type: Dict[str, int]
    reports_by_region: Dict[str, int]
    community_participation: Dict[str, Any]
    false_positive_rate: float

class WeatherAnalytics(BaseModel):
    stations_active: int
    data_points_today: int
    extreme_weather_events: int
    forecast_accuracy: float
    temperature_trends: List[Dict[str, Any]]
    precipitation_data: List[Dict[str, Any]]
    alert_correlations: Dict[str, Any]

class NewsAnalytics(BaseModel):
    articles_processed: int
    sources_monitored: int
    sentiment_distribution: Dict[str, float]
    misinformation_detected: int
    trending_topics: List[Dict[str, Any]]
    language_breakdown: Dict[str, int]

class SystemHealth(BaseModel):
    api_status: str
    database_status: str
    ml_models_status: str
    external_apis_status: Dict[str, str]
    response_times: Dict[str, float]
    error_rates: Dict[str, float]
    uptime_percentage: float

class ChartData(BaseModel):
    type: str  # 'line', 'bar', 'pie', 'area'
    title: str
    labels: List[str]
    datasets: List[Dict[str, Any]]
    options: Optional[Dict[str, Any]] = None

# Endpoints
@router.get("/metrics", response_model=DashboardMetrics)
async def get_dashboard_metrics(
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session),
    supabase = Depends(get_supabase_client)
):
    """Get high-level dashboard metrics"""
    try:
        # TODO: Query actual metrics from databases
        # For now, returning placeholder data
        
        metrics = DashboardMetrics(
            total_users=15247,
            active_users_24h=3456,
            total_reports=8932,
            verified_reports=7841,
            active_alerts=23,
            critical_alerts=3,
            weather_stations=156,
            ml_predictions_today=234,
            system_health={
                "api": "healthy",
                "database": "healthy",
                "ml_models": "healthy",
                "external_apis": "degraded"
            }
        )
        
        logger.info(f"Dashboard metrics retrieved for user {current_user.id}")
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting dashboard metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get dashboard metrics"
        )

@router.get("/disasters", response_model=DisasterStats)
async def get_disaster_statistics(
    date_range: Optional[DateRange] = None,
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Get disaster statistics and trends"""
    try:
        # Set default date range if not provided
        if not date_range:
            date_range = DateRange(
                start_date=datetime.utcnow() - timedelta(days=30),
                end_date=datetime.utcnow()
            )
        
        # TODO: Query actual disaster data from MySQL
        disaster_stats = DisasterStats(
            total_disasters=245,
            by_type={
                "flood": 89,
                "heatwave": 67,
                "earthquake": 34,
                "wildfire": 28,
                "cyclone": 15,
                "drought": 12
            },
            by_severity={
                "low": 98,
                "medium": 87,
                "high": 45,
                "critical": 15
            },
            by_region={
                "North America": 78,
                "Europe": 56,
                "Asia": 67,
                "South America": 23,
                "Africa": 21
            },
            trend_data=[
                {"date": "2024-01-01", "count": 12, "severity_avg": 2.3},
                {"date": "2024-01-02", "count": 8, "severity_avg": 1.9},
                {"date": "2024-01-03", "count": 15, "severity_avg": 2.7}
            ],
            prediction_accuracy=0.847
        )
        
        logger.info(f"Disaster statistics retrieved for user {current_user.id}")
        return disaster_stats
        
    except Exception as e:
        logger.error(f"Error getting disaster statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get disaster statistics"
        )

@router.get("/users", response_model=UserActivityStats)
async def get_user_activity_stats(
    days: int = 30,
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Get user activity statistics (admin only)"""
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # TODO: Query actual user data from MySQL
        user_stats = UserActivityStats(
            new_registrations=[
                {"date": "2024-01-01", "count": 45},
                {"date": "2024-01-02", "count": 67},
                {"date": "2024-01-03", "count": 52}
            ],
            daily_active_users=[
                {"date": "2024-01-01", "count": 2340},
                {"date": "2024-01-02", "count": 2567},
                {"date": "2024-01-03", "count": 2234}
            ],
            user_engagement={
                "avg_session_duration": 18.5,  # minutes
                "reports_per_user": 2.3,
                "alerts_acknowledged_rate": 0.78
            },
            top_regions=[
                {"region": "California", "users": 2340},
                {"region": "Texas", "users": 1890},
                {"region": "Florida", "users": 1567}
            ],
            device_breakdown={
                "mobile": 8456,
                "desktop": 4321,
                "tablet": 2470
            }
        )
        
        logger.info(f"User activity stats retrieved for admin {current_user.id}")
        return user_stats
        
    except Exception as e:
        logger.error(f"Error getting user activity stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user activity statistics"
        )

@router.get("/reports", response_model=ReportAnalytics)
async def get_report_analytics(
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get community report analytics"""
    try:
        # TODO: Query actual report data from Supabase
        report_analytics = ReportAnalytics(
            total_reports=8932,
            verification_rate=0.837,  # 83.7%
            average_response_time=4.2,
            reports_by_type={
                "flood": 3456,
                "heatwave": 2234,
                "earthquake": 1567,
                "wildfire": 1234,
                "other": 441
            },
            reports_by_region={
                "Urban": 5234,
                "Suburban": 2456,
                "Rural": 1242
            },
            community_participation={
                "active_reporters": 1567,
                "verified_reporters": 892,
                "report_upvotes": 12456,
                "report_downvotes": 1234
            },
            false_positive_rate=0.163
        )
        
        logger.info(f"Report analytics retrieved for user {current_user.id}")
        return report_analytics
        
    except Exception as e:
        logger.error(f"Error getting report analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get report analytics"
        )

@router.get("/weather", response_model=WeatherAnalytics)
async def get_weather_analytics(
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Get weather data analytics"""
    try:
        # TODO: Query actual weather data from MySQL
        weather_analytics = WeatherAnalytics(
            stations_active=156,
            data_points_today=45678,
            extreme_weather_events=23,
            forecast_accuracy=0.892,
            temperature_trends=[
                {"date": "2024-01-01", "avg_temp": 22.5, "max_temp": 28.1, "min_temp": 16.9},
                {"date": "2024-01-02", "avg_temp": 24.2, "max_temp": 29.8, "min_temp": 18.6}
            ],
            precipitation_data=[
                {"date": "2024-01-01", "rainfall": 12.5, "humidity": 78.2},
                {"date": "2024-01-02", "rainfall": 0.0, "humidity": 65.4}
            ],
            alert_correlations={
                "weather_to_alerts": 0.78,
                "prediction_accuracy": 0.85,
                "false_alarm_rate": 0.12
            }
        )
        
        logger.info(f"Weather analytics retrieved for user {current_user.id}")
        return weather_analytics
        
    except Exception as e:
        logger.error(f"Error getting weather analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get weather analytics"
        )

@router.get("/news", response_model=NewsAnalytics)
async def get_news_analytics(
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Get news and media analytics"""
    try:
        # TODO: Query actual news data from MySQL
        news_analytics = NewsAnalytics(
            articles_processed=12456,
            sources_monitored=89,
            sentiment_distribution={
                "positive": 0.23,
                "neutral": 0.45,
                "negative": 0.32
            },
            misinformation_detected=234,
            trending_topics=[
                {"topic": "climate change", "mentions": 456, "sentiment": -0.2},
                {"topic": "emergency preparedness", "mentions": 234, "sentiment": 0.1},
                {"topic": "flood warning", "mentions": 189, "sentiment": -0.4}
            ],
            language_breakdown={
                "english": 8456,
                "spanish": 2134,
                "french": 1234,
                "other": 632
            }
        )
        
        logger.info(f"News analytics retrieved for user {current_user.id}")
        return news_analytics
        
    except Exception as e:
        logger.error(f"Error getting news analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get news analytics"
        )

@router.get("/system-health", response_model=SystemHealth)
async def get_system_health(
    current_user: User = Depends(get_current_user)
):
    """Get system health status (admin only)"""
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # TODO: Check actual system health
        system_health = SystemHealth(
            api_status="healthy",
            database_status="healthy",
            ml_models_status="healthy",
            external_apis_status={
                "openweathermap": "healthy",
                "google_maps": "healthy",
                "news_api": "degraded",
                "twitter_api": "healthy",
                "twilio": "healthy"
            },
            response_times={
                "api_avg": 145.6,  # ms
                "database_avg": 23.4,
                "ml_inference_avg": 1234.5
            },
            error_rates={
                "api_errors": 0.012,  # 1.2%
                "database_errors": 0.003,
                "ml_errors": 0.045
            },
            uptime_percentage=99.87
        )
        
        logger.info(f"System health retrieved for admin {current_user.id}")
        return system_health
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get system health"
        )

@router.get("/charts/{chart_type}", response_model=ChartData)
async def get_chart_data(
    chart_type: str,
    period: str = "7d",
    current_user: User = Depends(get_current_user)
):
    """Get specific chart data for dashboard visualizations"""
    try:
        # Validate chart type
        allowed_charts = [
            "disaster_trends", "user_activity", "weather_patterns",
            "report_verification", "alert_response", "system_performance"
        ]
        
        if chart_type not in allowed_charts:
            raise ValidationError(f"Chart type must be one of: {', '.join(allowed_charts)}")
        
        # TODO: Generate actual chart data based on chart_type and period
        # For now, returning sample data
        
        if chart_type == "disaster_trends":
            chart_data = ChartData(
                type="line",
                title="Disaster Trends Over Time",
                labels=["Jan 1", "Jan 2", "Jan 3", "Jan 4", "Jan 5", "Jan 6", "Jan 7"],
                datasets=[
                    {
                        "label": "Flood",
                        "data": [12, 8, 15, 22, 18, 25, 19],
                        "borderColor": "rgb(59, 130, 246)",
                        "backgroundColor": "rgba(59, 130, 246, 0.1)"
                    },
                    {
                        "label": "Heatwave",
                        "data": [5, 12, 8, 15, 9, 14, 16],
                        "borderColor": "rgb(239, 68, 68)",
                        "backgroundColor": "rgba(239, 68, 68, 0.1)"
                    }
                ],
                options={
                    "responsive": True,
                    "scales": {
                        "y": {"beginAtZero": True}
                    }
                }
            )
        elif chart_type == "user_activity":
            chart_data = ChartData(
                type="bar",
                title="Daily Active Users",
                labels=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                datasets=[
                    {
                        "label": "Active Users",
                        "data": [2340, 2567, 2234, 2789, 2456, 1890, 1567],
                        "backgroundColor": "rgba(34, 197, 94, 0.8)"
                    }
                ]
            )
        else:
            # Default placeholder chart
            chart_data = ChartData(
                type="line",
                title=f"{chart_type.replace('_', ' ').title()}",
                labels=["1", "2", "3", "4", "5"],
                datasets=[
                    {
                        "label": "Data",
                        "data": [10, 20, 15, 25, 30],
                        "borderColor": "rgb(168, 85, 247)"
                    }
                ]
            )
        
        logger.info(f"Chart data '{chart_type}' retrieved for user {current_user.id}")
        return chart_data
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting chart data for {chart_type}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get chart data"
        )

@router.get("/export/{data_type}")
async def export_data(
    data_type: str,
    format: str = "csv",
    date_range: Optional[DateRange] = None,
    current_user: User = Depends(get_current_user)
):
    """Export dashboard data (admin only)"""
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # Validate export parameters
        allowed_data_types = ["users", "reports", "alerts", "disasters", "weather"]
        allowed_formats = ["csv", "json", "xlsx"]
        
        if data_type not in allowed_data_types:
            raise ValidationError(f"Data type must be one of: {', '.join(allowed_data_types)}")
        
        if format not in allowed_formats:
            raise ValidationError(f"Format must be one of: {', '.join(allowed_formats)}")
        
        # TODO: Generate actual export data
        # For now, return placeholder response
        
        logger.info(f"Data export '{data_type}' in '{format}' format requested by admin {current_user.id}")
        
        return Response(
            content="Export data would be here",
            media_type="text/plain",
            headers={
                "Content-Disposition": f"attachment; filename={data_type}_export.{format}"
            }
        )
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error exporting data {data_type}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export data"
        )