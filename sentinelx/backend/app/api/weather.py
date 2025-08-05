"""
SentinelX Weather API
Handles weather data collection, forecasting, and disaster predictions
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import asyncio
import json

# Core imports
from app.core.security import get_current_user
from app.core.database import get_mysql_session, get_redis_client
from app.core.exceptions import (
    WeatherAPIError, InvalidCoordinatesError, ExternalAPIError
)
from app.core.logging import APILogger
from app.core.config import settings, APIConfig

# Services
from app.services.weather_service import WeatherService
from app.services.location_service import LocationService
from app.services.cache_service import CacheService

router = APIRouter()
weather_service = WeatherService()
location_service = LocationService()
cache_service = CacheService()

# Pydantic models
class WeatherCurrent(BaseModel):
    location: Dict[str, Any]
    temperature: float
    humidity: float
    pressure: float
    wind_speed: float
    wind_direction: int
    visibility: float
    uv_index: float
    condition: str
    condition_code: int
    icon: str
    feels_like: float
    dew_point: float
    cloud_cover: int
    timestamp: datetime
    source: str

class WeatherForecast(BaseModel):
    date: str
    high_temp: float
    low_temp: float
    condition: str
    condition_code: int
    icon: str
    precipitation_chance: float
    precipitation_amount: float
    wind_speed: float
    humidity: float
    uv_index: float

class WeatherAlert(BaseModel):
    id: str
    type: str
    severity: str
    title: str
    description: str
    start_time: datetime
    end_time: datetime
    areas: List[str]
    urgency: str
    certainty: str

class WeatherResponse(BaseModel):
    current: WeatherCurrent
    forecast: List[WeatherForecast]
    alerts: List[WeatherAlert]
    disaster_risk: Dict[str, float]
    cache_timestamp: datetime
    data_age_minutes: float

class HistoricalWeatherQuery(BaseModel):
    lat: float
    lng: float
    start_date: str
    end_date: str
    parameters: Optional[List[str]] = None

class WeatherStatsResponse(BaseModel):
    location: Dict[str, Any]
    period: Dict[str, str]
    statistics: Dict[str, Any]
    extremes: Dict[str, Any]
    trends: Dict[str, Any]

# Weather endpoints
@router.get("/current/{lat}/{lng}")
async def get_current_weather(
    lat: float,
    lng: float,
    units: str = Query("metric", regex="^(metric|imperial|kelvin)$"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get current weather conditions for a location"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        # Check cache first
        cache_key = f"weather:current:{lat}:{lng}:{units}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Get current weather from service
        weather_data = await weather_service.get_current_weather(lat, lng, units)
        
        if not weather_data:
            raise WeatherAPIError("Unable to fetch weather data for this location")
        
        # Get location details
        location_info = await location_service.reverse_geocode(lat, lng)
        
        # Calculate disaster risk
        disaster_risk = await weather_service.calculate_disaster_risk(weather_data)
        
        # Store in database for historical tracking
        background_task = BackgroundTasks()
        background_task.add_task(
            store_weather_data,
            lat, lng, weather_data
        )
        
        current_weather = WeatherCurrent(
            location=location_info,
            temperature=weather_data.get('temperature', 0),
            humidity=weather_data.get('humidity', 0),
            pressure=weather_data.get('pressure', 0),
            wind_speed=weather_data.get('wind_speed', 0),
            wind_direction=weather_data.get('wind_direction', 0),
            visibility=weather_data.get('visibility', 0),
            uv_index=weather_data.get('uv_index', 0),
            condition=weather_data.get('condition', 'Unknown'),
            condition_code=weather_data.get('condition_code', 0),
            icon=weather_data.get('icon', ''),
            feels_like=weather_data.get('feels_like', 0),
            dew_point=weather_data.get('dew_point', 0),
            cloud_cover=weather_data.get('cloud_cover', 0),
            timestamp=datetime.utcnow(),
            source=weather_data.get('source', 'openweathermap')
        )
        
        response_data = {
            "current": current_weather.dict(),
            "disaster_risk": disaster_risk,
            "cache_timestamp": datetime.utcnow(),
            "data_age_minutes": 0
        }
        
        # Cache for 10 minutes
        await cache_service.set(cache_key, response_data, ttl=600)
        
        return response_data
        
    except Exception as e:
        APILogger.log_error(e, f"/weather/current/{lat}/{lng}")
        if isinstance(e, (InvalidCoordinatesError, WeatherAPIError)):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get current weather"
        )

@router.get("/forecast/{lat}/{lng}")
async def get_weather_forecast(
    lat: float,
    lng: float,
    days: int = Query(7, ge=1, le=14, description="Number of days to forecast"),
    units: str = Query("metric", regex="^(metric|imperial|kelvin)$"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get weather forecast for a location"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        # Check cache first
        cache_key = f"weather:forecast:{lat}:{lng}:{days}:{units}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Get forecast from service
        forecast_data = await weather_service.get_forecast(lat, lng, days, units)
        
        if not forecast_data:
            raise WeatherAPIError("Unable to fetch forecast data for this location")
        
        # Get location details
        location_info = await location_service.reverse_geocode(lat, lng)
        
        # Process forecast data
        forecast_list = []
        for day_data in forecast_data.get('daily', []):
            forecast_list.append(WeatherForecast(
                date=day_data.get('date', ''),
                high_temp=day_data.get('high_temp', 0),
                low_temp=day_data.get('low_temp', 0),
                condition=day_data.get('condition', 'Unknown'),
                condition_code=day_data.get('condition_code', 0),
                icon=day_data.get('icon', ''),
                precipitation_chance=day_data.get('precipitation_chance', 0),
                precipitation_amount=day_data.get('precipitation_amount', 0),
                wind_speed=day_data.get('wind_speed', 0),
                humidity=day_data.get('humidity', 0),
                uv_index=day_data.get('uv_index', 0)
            ))
        
        # Get weather alerts
        alerts = await weather_service.get_weather_alerts(lat, lng)
        weather_alerts = []
        
        for alert in alerts:
            weather_alerts.append(WeatherAlert(
                id=alert.get('id', ''),
                type=alert.get('type', ''),
                severity=alert.get('severity', 'minor'),
                title=alert.get('title', ''),
                description=alert.get('description', ''),
                start_time=datetime.fromisoformat(alert.get('start_time', datetime.utcnow().isoformat())),
                end_time=datetime.fromisoformat(alert.get('end_time', datetime.utcnow().isoformat())),
                areas=alert.get('areas', []),
                urgency=alert.get('urgency', 'unknown'),
                certainty=alert.get('certainty', 'unknown')
            ))
        
        # Calculate disaster risk for forecast period
        forecast_disaster_risk = await weather_service.calculate_forecast_disaster_risk(forecast_data)
        
        response_data = WeatherResponse(
            current=await get_current_weather(lat, lng, units, current_user),
            forecast=forecast_list,
            alerts=weather_alerts,
            disaster_risk=forecast_disaster_risk,
            cache_timestamp=datetime.utcnow(),
            data_age_minutes=0
        )
        
        # Cache for 1 hour
        await cache_service.set(cache_key, response_data.dict(), ttl=3600)
        
        return response_data
        
    except Exception as e:
        APILogger.log_error(e, f"/weather/forecast/{lat}/{lng}")
        if isinstance(e, (InvalidCoordinatesError, WeatherAPIError)):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get weather forecast"
        )

@router.get("/alerts/{lat}/{lng}")
async def get_weather_alerts(
    lat: float,
    lng: float,
    active_only: bool = Query(True, description="Only return active alerts"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get weather alerts for a specific location"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        # Get alerts from weather service
        alerts = await weather_service.get_weather_alerts(lat, lng, active_only)
        
        weather_alerts = []
        for alert in alerts:
            # Check if alert is still active
            end_time = datetime.fromisoformat(alert.get('end_time', datetime.utcnow().isoformat()))
            is_active = end_time > datetime.utcnow()
            
            if active_only and not is_active:
                continue
            
            weather_alerts.append(WeatherAlert(
                id=alert.get('id', ''),
                type=alert.get('type', ''),
                severity=alert.get('severity', 'minor'),
                title=alert.get('title', ''),
                description=alert.get('description', ''),
                start_time=datetime.fromisoformat(alert.get('start_time', datetime.utcnow().isoformat())),
                end_time=end_time,
                areas=alert.get('areas', []),
                urgency=alert.get('urgency', 'unknown'),
                certainty=alert.get('certainty', 'unknown')
            ))
        
        return {
            "location": await location_service.reverse_geocode(lat, lng),
            "alerts": weather_alerts,
            "count": len(weather_alerts),
            "timestamp": datetime.utcnow()
        }
        
    except Exception as e:
        APILogger.log_error(e, f"/weather/alerts/{lat}/{lng}")
        if isinstance(e, InvalidCoordinatesError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get weather alerts"
        )

@router.post("/historical")
async def get_historical_weather(
    query: HistoricalWeatherQuery,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get historical weather data for analysis"""
    
    try:
        # Validate coordinates
        if not (-90 <= query.lat <= 90) or not (-180 <= query.lng <= 180):
            raise InvalidCoordinatesError(query.lat, query.lng)
        
        # Validate date range
        try:
            start_date = datetime.fromisoformat(query.start_date)
            end_date = datetime.fromisoformat(query.end_date)
        except ValueError:
            raise ValidationError("Invalid date format. Use ISO format (YYYY-MM-DD)")
        
        if start_date >= end_date:
            raise ValidationError("Start date must be before end date")
        
        if (end_date - start_date).days > 365:
            raise ValidationError("Date range cannot exceed 365 days")
        
        # Check cache first
        cache_key = f"weather:historical:{query.lat}:{query.lng}:{query.start_date}:{query.end_date}"
        cached_data = await cache_service.get(cache_key)
        
        if cached_data:
            return cached_data
        
        # Query database for historical data
        async with get_mysql_session() as session:
            parameters = query.parameters or ['temperature', 'humidity', 'pressure', 'wind_speed', 'rainfall']
            
            # Build dynamic query based on requested parameters
            select_fields = ['recorded_at', 'location_lat', 'location_lng']
            select_fields.extend(parameters)
            
            result = await session.execute(
                f"""
                SELECT {', '.join(select_fields)}
                FROM weather_data 
                WHERE location_lat BETWEEN %s AND %s
                AND location_lng BETWEEN %s AND %s
                AND recorded_at BETWEEN %s AND %s
                ORDER BY recorded_at
                """,
                (
                    query.lat - 0.1, query.lat + 0.1,  # ~11km radius
                    query.lng - 0.1, query.lng + 0.1,
                    start_date, end_date
                )
            )
            
            rows = result.fetchall()
            
            if not rows:
                # Try to fetch from external API for recent dates
                if start_date > datetime.utcnow() - timedelta(days=30):
                    historical_data = await weather_service.get_historical_weather(
                        query.lat, query.lng, start_date, end_date
                    )
                    
                    if historical_data:
                        return historical_data
                
                return {
                    "location": await location_service.reverse_geocode(query.lat, query.lng),
                    "period": {"start": query.start_date, "end": query.end_date},
                    "data": [],
                    "message": "No historical data available for this location and time period"
                }
            
            # Process data
            data_points = []
            for row in rows:
                data_point = {
                    "timestamp": row[0].isoformat(),
                    "location": {"lat": float(row[1]), "lng": float(row[2])}
                }
                
                for i, param in enumerate(parameters):
                    if i + 3 < len(row):  # Skip timestamp and location columns
                        data_point[param] = float(row[i + 3]) if row[i + 3] is not None else None
                
                data_points.append(data_point)
            
            response_data = {
                "location": await location_service.reverse_geocode(query.lat, query.lng),
                "period": {"start": query.start_date, "end": query.end_date},
                "parameters": parameters,
                "data": data_points,
                "count": len(data_points)
            }
            
            # Cache for 1 day (historical data doesn't change)
            await cache_service.set(cache_key, response_data, ttl=86400)
            
            return response_data
        
    except Exception as e:
        APILogger.log_error(e, "/weather/historical")
        if isinstance(e, (InvalidCoordinatesError, ValidationError)):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get historical weather data"
        )

@router.get("/statistics/{lat}/{lng}")
async def get_weather_statistics(
    lat: float,
    lng: float,
    days_back: int = Query(30, ge=1, le=365, description="Days to analyze"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get weather statistics and trends for a location"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_back)
        
        async with get_mysql_session() as session:
            # Get statistical data
            stats_result = await session.execute(
                """
                SELECT 
                    AVG(temperature) as avg_temp,
                    MIN(temperature) as min_temp,
                    MAX(temperature) as max_temp,
                    AVG(humidity) as avg_humidity,
                    AVG(pressure) as avg_pressure,
                    AVG(wind_speed) as avg_wind_speed,
                    SUM(rainfall) as total_rainfall,
                    COUNT(*) as data_points
                FROM weather_data 
                WHERE location_lat BETWEEN %s AND %s
                AND location_lng BETWEEN %s AND %s
                AND recorded_at BETWEEN %s AND %s
                """,
                (
                    lat - 0.05, lat + 0.05,  # ~5.5km radius
                    lng - 0.05, lng + 0.05,
                    start_date, end_date
                )
            )
            
            stats_row = stats_result.fetchone()
            
            if not stats_row or stats_row[7] == 0:  # No data points
                return {
                    "location": await location_service.reverse_geocode(lat, lng),
                    "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
                    "message": "Insufficient data for statistical analysis"
                }
            
            # Get trend data (daily averages)
            trend_result = await session.execute(
                """
                SELECT 
                    DATE(recorded_at) as date,
                    AVG(temperature) as avg_temp,
                    AVG(humidity) as avg_humidity,
                    SUM(rainfall) as daily_rainfall
                FROM weather_data 
                WHERE location_lat BETWEEN %s AND %s
                AND location_lng BETWEEN %s AND %s
                AND recorded_at BETWEEN %s AND %s
                GROUP BY DATE(recorded_at)
                ORDER BY date
                """,
                (
                    lat - 0.05, lat + 0.05,
                    lng - 0.05, lng + 0.05,
                    start_date, end_date
                )
            )
            
            trend_rows = trend_result.fetchall()
            
            # Calculate trends
            trends = {}
            if len(trend_rows) > 1:
                # Simple linear trend calculation
                temp_trend = calculate_trend([row[1] for row in trend_rows if row[1] is not None])
                humidity_trend = calculate_trend([row[2] for row in trend_rows if row[2] is not None])
                
                trends = {
                    "temperature": temp_trend,
                    "humidity": humidity_trend,
                    "daily_data_points": len(trend_rows)
                }
            
            response_data = WeatherStatsResponse(
                location=await location_service.reverse_geocode(lat, lng),
                period={"start": start_date.isoformat(), "end": end_date.isoformat()},
                statistics={
                    "temperature": {
                        "average": float(stats_row[0]) if stats_row[0] else None,
                        "minimum": float(stats_row[1]) if stats_row[1] else None,
                        "maximum": float(stats_row[2]) if stats_row[2] else None
                    },
                    "humidity": {"average": float(stats_row[3]) if stats_row[3] else None},
                    "pressure": {"average": float(stats_row[4]) if stats_row[4] else None},
                    "wind_speed": {"average": float(stats_row[5]) if stats_row[5] else None},
                    "rainfall": {"total": float(stats_row[6]) if stats_row[6] else None},
                    "data_points": int(stats_row[7])
                },
                extremes={
                    "hottest_temperature": float(stats_row[2]) if stats_row[2] else None,
                    "coldest_temperature": float(stats_row[1]) if stats_row[1] else None
                },
                trends=trends
            )
            
            return response_data
        
    except Exception as e:
        APILogger.log_error(e, f"/weather/statistics/{lat}/{lng}")
        if isinstance(e, InvalidCoordinatesError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get weather statistics"
        )

@router.get("/disaster-risk/{lat}/{lng}")
async def get_disaster_risk_assessment(
    lat: float,
    lng: float,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get disaster risk assessment based on current weather conditions"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        # Get current weather
        current_weather = await weather_service.get_current_weather(lat, lng)
        
        if not current_weather:
            raise WeatherAPIError("Unable to fetch weather data for risk assessment")
        
        # Get forecast data for enhanced risk analysis
        forecast_data = await weather_service.get_forecast(lat, lng, 3)  # 3-day forecast
        
        # Calculate comprehensive disaster risk
        risk_assessment = await weather_service.calculate_comprehensive_disaster_risk(
            current_weather, forecast_data, lat, lng
        )
        
        return {
            "location": await location_service.reverse_geocode(lat, lng),
            "assessment_time": datetime.utcnow(),
            "overall_risk": risk_assessment.get('overall_risk', 'low'),
            "risk_score": risk_assessment.get('risk_score', 0.0),
            "risk_factors": risk_assessment.get('risk_factors', {}),
            "recommendations": risk_assessment.get('recommendations', []),
            "specific_risks": {
                "flood": risk_assessment.get('flood_risk', 0.0),
                "heatwave": risk_assessment.get('heatwave_risk', 0.0),
                "wildfire": risk_assessment.get('wildfire_risk', 0.0),
                "storm": risk_assessment.get('storm_risk', 0.0)
            },
            "data_quality": risk_assessment.get('data_quality', 'good')
        }
        
    except Exception as e:
        APILogger.log_error(e, f"/weather/disaster-risk/{lat}/{lng}")
        if isinstance(e, (InvalidCoordinatesError, WeatherAPIError)):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get disaster risk assessment"
        )

# Helper functions
async def store_weather_data(lat: float, lng: float, weather_data: Dict[str, Any]):
    """Store weather data in database for historical tracking"""
    try:
        async with get_mysql_session() as session:
            await session.execute(
                """
                INSERT INTO weather_data 
                (location_lat, location_lng, temperature, humidity, pressure, 
                 wind_speed, rainfall, recorded_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    lat, lng,
                    weather_data.get('temperature'),
                    weather_data.get('humidity'),
                    weather_data.get('pressure'),
                    weather_data.get('wind_speed'),
                    weather_data.get('precipitation', 0),
                    datetime.utcnow()
                )
            )
            await session.commit()
    except Exception as e:
        APILogger.log_error(e, "store_weather_data")

def calculate_trend(values: List[float]) -> Dict[str, Any]:
    """Calculate simple linear trend for a list of values"""
    if len(values) < 2:
        return {"direction": "unknown", "slope": 0}
    
    n = len(values)
    x_sum = sum(range(n))
    y_sum = sum(values)
    xy_sum = sum(i * values[i] for i in range(n))
    x2_sum = sum(i * i for i in range(n))
    
    slope = (n * xy_sum - x_sum * y_sum) / (n * x2_sum - x_sum * x_sum)
    
    direction = "increasing" if slope > 0.1 else "decreasing" if slope < -0.1 else "stable"
    
    return {
        "direction": direction,
        "slope": round(slope, 4),
        "strength": "strong" if abs(slope) > 1 else "moderate" if abs(slope) > 0.5 else "weak"
    }