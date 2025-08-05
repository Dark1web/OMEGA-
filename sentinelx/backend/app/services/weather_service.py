"""
SentinelX Weather Service
Enhanced weather data collection with multiple API sources
"""

import httpx
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging

from app.core.config import settings
from app.core.logging import ServiceLogger

logger = ServiceLogger(__name__)

class WeatherService:
    """Enhanced weather service with multiple API integrations"""
    
    def __init__(self):
        self.openweather_base = "http://api.openweathermap.org/data/2.5"
        self.openweather_pro_base = "https://pro.openweathermap.org/data/2.5"
        self.weatherapi_base = "http://api.weatherapi.com/v1"
        
        # API Keys
        self.openweather_key = settings.OPENWEATHERMAP_API_KEY
        self.openweather_pro_key = settings.OPENWEATHERMAP_PRO_API_KEY
        self.weatherapi_key = settings.WEATHERAPI_API_KEY
        
        # HTTP client
        self.client = httpx.AsyncClient(timeout=30.0)

    async def get_current_weather(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get current weather from OpenWeatherMap API"""
        try:
            url = f"{self.openweather_base}/weather"
            params = {
                "lat": lat,
                "lon": lng,
                "appid": self.openweather_key,
                "units": "metric"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return {
                "temperature": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "pressure": data["main"]["pressure"],
                "wind_speed": data["wind"]["speed"],
                "wind_direction": data["wind"].get("deg", 0),
                "description": data["weather"][0]["description"],
                "icon": data["weather"][0]["icon"],
                "visibility": data.get("visibility", 10000),
                "clouds": data["clouds"]["all"],
                "sunrise": data["sys"]["sunrise"],
                "sunset": data["sys"]["sunset"],
                "timestamp": datetime.utcnow().isoformat(),
                "source": "OpenWeatherMap"
            }
            
        except Exception as e:
            logger.error(f"Error fetching current weather: {e}")
            return None

    async def get_weather_forecast(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get 5-day weather forecast"""
        try:
            url = f"{self.openweather_base}/forecast"
            params = {
                "lat": lat,
                "lon": lng,
                "appid": self.openweather_key,
                "units": "metric"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Process forecast data
            forecast = []
            for item in data["list"]:
                forecast.append({
                    "datetime": item["dt"],
                    "temperature": item["main"]["temp"],
                    "humidity": item["main"]["humidity"],
                    "pressure": item["main"]["pressure"],
                    "wind_speed": item["wind"]["speed"],
                    "description": item["weather"][0]["description"],
                    "icon": item["weather"][0]["icon"],
                    "pop": item.get("pop", 0)  # Probability of precipitation
                })
            
            return {
                "forecast": forecast,
                "city": data["city"]["name"],
                "country": data["city"]["country"],
                "timestamp": datetime.utcnow().isoformat(),
                "source": "OpenWeatherMap"
            }
            
        except Exception as e:
            logger.error(f"Error fetching weather forecast: {e}")
            return None

    async def get_climate_forecast(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get climate forecast from OpenWeatherMap Pro API"""
        try:
            url = f"{self.openweather_pro_base}/forecast/climate"
            params = {
                "lat": lat,
                "lon": lng,
                "appid": self.openweather_pro_key,
                "units": "metric"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return {
                "climate_data": data,
                "timestamp": datetime.utcnow().isoformat(),
                "source": "OpenWeatherMap Pro"
            }
            
        except Exception as e:
            logger.error(f"Error fetching climate forecast: {e}")
            return None

    async def get_air_pollution(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get air pollution data from OpenWeatherMap API"""
        try:
            url = f"{self.openweather_base}/air_pollution"
            params = {
                "lat": lat,
                "lon": lng,
                "appid": self.openweather_key
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            aqi = data["list"][0]["main"]["aqi"]
            components = data["list"][0]["components"]
            
            # AQI level mapping
            aqi_levels = {
                1: "Good",
                2: "Fair", 
                3: "Moderate",
                4: "Poor",
                5: "Very Poor"
            }
            
            return {
                "aqi": aqi,
                "aqi_level": aqi_levels.get(aqi, "Unknown"),
                "components": {
                    "co": components.get("co", 0),
                    "no2": components.get("no2", 0),
                    "o3": components.get("o3", 0),
                    "so2": components.get("so2", 0),
                    "pm2_5": components.get("pm2_5", 0),
                    "pm10": components.get("pm10", 0),
                    "nh3": components.get("nh3", 0)
                },
                "timestamp": datetime.utcnow().isoformat(),
                "source": "OpenWeatherMap"
            }
            
        except Exception as e:
            logger.error(f"Error fetching air pollution data: {e}")
            return None

    async def get_weather_alerts(self, lat: float, lng: float) -> List[Dict[str, Any]]:
        """Get weather alerts from OpenWeatherMap API"""
        try:
            url = f"{self.openweather_base}/onecall"
            params = {
                "lat": lat,
                "lon": lng,
                "appid": self.openweather_key,
                "exclude": "current,minutely,hourly,daily",
                "units": "metric"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            alerts = []
            for alert in data.get("alerts", []):
                alerts.append({
                    "sender_name": alert["sender_name"],
                    "event": alert["event"],
                    "start": alert["start"],
                    "end": alert["end"],
                    "description": alert["description"],
                    "tags": alert.get("tags", [])
                })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error fetching weather alerts: {e}")
            return []

    async def get_weather_api_data(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get comprehensive weather data from WeatherAPI.com"""
        try:
            url = f"{self.weatherapi_base}/current.json"
            params = {
                "key": self.weatherapi_key,
                "q": f"{lat},{lng}",
                "aqi": "yes"
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return {
                "location": {
                    "name": data["location"]["name"],
                    "region": data["location"]["region"],
                    "country": data["location"]["country"],
                    "lat": data["location"]["lat"],
                    "lon": data["location"]["lon"],
                    "timezone": data["location"]["tz_id"]
                },
                "current": {
                    "temperature_c": data["current"]["temp_c"],
                    "temperature_f": data["current"]["temp_f"],
                    "feels_like_c": data["current"]["feelslike_c"],
                    "feels_like_f": data["current"]["feelslike_f"],
                    "humidity": data["current"]["humidity"],
                    "pressure_mb": data["current"]["pressure_mb"],
                    "wind_kph": data["current"]["wind_kph"],
                    "wind_mph": data["current"]["wind_mph"],
                    "wind_degree": data["current"]["wind_degree"],
                    "wind_dir": data["current"]["wind_dir"],
                    "condition": {
                        "text": data["current"]["condition"]["text"],
                        "icon": data["current"]["condition"]["icon"],
                        "code": data["current"]["condition"]["code"]
                    },
                    "uv": data["current"]["uv"],
                    "gust_kph": data["current"]["gust_kph"],
                    "gust_mph": data["current"]["gust_mph"]
                },
                "air_quality": data.get("current", {}).get("air_quality", {}),
                "timestamp": datetime.utcnow().isoformat(),
                "source": "WeatherAPI.com"
            }
            
        except Exception as e:
            logger.error(f"Error fetching WeatherAPI data: {e}")
            return None

    async def get_comprehensive_weather_data(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get comprehensive weather data from multiple sources"""
        try:
            # Fetch data from multiple sources concurrently
            tasks = [
                self.get_current_weather(lat, lng),
                self.get_weather_forecast(lat, lng),
                self.get_air_pollution(lat, lng),
                self.get_weather_alerts(lat, lng),
                self.get_weather_api_data(lat, lng)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            current_weather, forecast, air_pollution, alerts, weather_api = results
            
            # Combine and process data
            comprehensive_data = {
                "location": {
                    "lat": lat,
                    "lng": lng,
                    "timestamp": datetime.utcnow().isoformat()
                },
                "current_weather": current_weather if not isinstance(current_weather, Exception) else None,
                "forecast": forecast if not isinstance(forecast, Exception) else None,
                "air_pollution": air_pollution if not isinstance(air_pollution, Exception) else None,
                "alerts": alerts if not isinstance(alerts, Exception) else [],
                "weather_api": weather_api if not isinstance(weather_api, Exception) else None,
                "data_sources": {
                    "openweather": current_weather is not None,
                    "weatherapi": weather_api is not None,
                    "air_pollution": air_pollution is not None,
                    "alerts": len(alerts) > 0 if isinstance(alerts, list) else False
                }
            }
            
            # Calculate disaster risk based on weather conditions
            comprehensive_data["risk_assessment"] = self._calculate_weather_risk(
                current_weather, air_pollution, alerts
            )
            
            return comprehensive_data
            
        except Exception as e:
            logger.error(f"Error fetching comprehensive weather data: {e}")
            return None

    def _calculate_weather_risk(self, current_weather: Dict, air_pollution: Dict, alerts: List) -> Dict[str, Any]:
        """Calculate disaster risk based on weather conditions"""
        risk_score = 0
        risk_factors = []
        
        if not current_weather:
            return {"risk_score": 0, "risk_level": "unknown", "factors": []}
        
        # Temperature risk
        temp = current_weather.get("temperature", 20)
        if temp > 40:
            risk_score += 30
            risk_factors.append({"factor": "extreme_heat", "value": temp, "weight": 30})
        elif temp < -10:
            risk_score += 25
            risk_factors.append({"factor": "extreme_cold", "value": temp, "weight": 25})
        
        # Wind risk
        wind_speed = current_weather.get("wind_speed", 0)
        if wind_speed > 50:
            risk_score += 40
            risk_factors.append({"factor": "high_winds", "value": wind_speed, "weight": 40})
        elif wind_speed > 25:
            risk_score += 20
            risk_factors.append({"factor": "moderate_winds", "value": wind_speed, "weight": 20})
        
        # Air pollution risk
        if air_pollution:
            aqi = air_pollution.get("aqi", 1)
            if aqi >= 4:
                risk_score += 25
                risk_factors.append({"factor": "poor_air_quality", "value": aqi, "weight": 25})
            elif aqi >= 3:
                risk_score += 15
                risk_factors.append({"factor": "moderate_air_quality", "value": aqi, "weight": 15})
        
        # Alert risk
        if alerts:
            risk_score += len(alerts) * 10
            risk_factors.append({"factor": "weather_alerts", "value": len(alerts), "weight": len(alerts) * 10})
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 30:
            risk_level = "medium"
        elif risk_score >= 10:
            risk_level = "low"
        else:
            risk_level = "minimal"
        
        return {
            "risk_score": min(risk_score, 100),
            "risk_level": risk_level,
            "factors": risk_factors
        }

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

# Global instance
weather_service = WeatherService()