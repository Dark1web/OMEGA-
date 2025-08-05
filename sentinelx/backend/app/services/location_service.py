"""
SentinelX Location Service
Handles geocoding, reverse geocoding, and geospatial calculations
"""

import httpx
import math
from typing import Dict, Any, Optional, List, Tuple
import asyncio

from app.core.config import settings
from app.core.database import get_mysql_session, get_supabase_client
from app.core.exceptions import LocationNotFoundError, ExternalAPIError
from app.core.logging import APILogger

class LocationService:
    """Location and geospatial services"""
    
    def __init__(self):
        self.google_api_key = settings.GOOGLE_MAPS_API_KEY
        self.timeout = 10
    
    async def geocode(self, address: str) -> Optional[Dict[str, Any]]:
        """Convert address to coordinates"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    "https://maps.googleapis.com/maps/api/geocode/json",
                    params={
                        "address": address,
                        "key": self.google_api_key
                    }
                )
                
                if response.status_code != 200:
                    raise ExternalAPIError("Google Maps API", "Geocoding request failed")
                
                data = response.json()
                
                if data.get("status") != "OK" or not data.get("results"):
                    return None
                
                result = data["results"][0]
                location = result["geometry"]["location"]
                
                return {
                    "lat": location["lat"],
                    "lng": location["lng"],
                    "formatted_address": result["formatted_address"],
                    "place_id": result.get("place_id"),
                    "types": result.get("types", []),
                    "components": result.get("address_components", [])
                }
                
        except httpx.TimeoutException:
            raise ExternalAPIError("Google Maps API", "Geocoding timeout")
        except Exception as e:
            APILogger.log_error(e, "LocationService.geocode")
            return None
    
    async def reverse_geocode(self, lat: float, lng: float) -> Dict[str, Any]:
        """Convert coordinates to address"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    "https://maps.googleapis.com/maps/api/geocode/json",
                    params={
                        "latlng": f"{lat},{lng}",
                        "key": self.google_api_key
                    }
                )
                
                if response.status_code != 200:
                    return {
                        "lat": lat,
                        "lng": lng,
                        "formatted_address": f"{lat}, {lng}",
                        "city": "Unknown",
                        "country": "Unknown"
                    }
                
                data = response.json()
                
                if data.get("status") != "OK" or not data.get("results"):
                    return {
                        "lat": lat,
                        "lng": lng,
                        "formatted_address": f"{lat}, {lng}",
                        "city": "Unknown",
                        "country": "Unknown"
                    }
                
                result = data["results"][0]
                components = result.get("address_components", [])
                
                # Extract city and country
                city = "Unknown"
                country = "Unknown"
                
                for component in components:
                    types = component.get("types", [])
                    if "locality" in types or "administrative_area_level_2" in types:
                        city = component["long_name"]
                    elif "country" in types:
                        country = component["long_name"]
                
                return {
                    "lat": lat,
                    "lng": lng,
                    "formatted_address": result["formatted_address"],
                    "city": city,
                    "country": country,
                    "place_id": result.get("place_id"),
                    "components": components
                }
                
        except Exception as e:
            APILogger.log_error(e, "LocationService.reverse_geocode")
            # Return basic location info if geocoding fails
            return {
                "lat": lat,
                "lng": lng,
                "formatted_address": f"{lat}, {lng}",
                "city": "Unknown",
                "country": "Unknown"
            }
    
    def calculate_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate distance between two points in meters using Haversine formula"""
        R = 6371000  # Earth's radius in meters
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat / 2) * math.sin(delta_lat / 2) +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lng / 2) * math.sin(delta_lng / 2))
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    def calculate_bounding_box(self, lat: float, lng: float, radius: int) -> Dict[str, float]:
        """Calculate bounding box for a circular area"""
        # Rough conversion from meters to degrees
        lat_delta = radius / 111000  # 1 degree lat ≈ 111km
        lng_delta = radius / (111000 * abs(math.cos(math.radians(lat))))
        
        return {
            "north": lat + lat_delta,
            "south": lat - lat_delta,
            "east": lng + lng_delta,
            "west": lng - lng_delta
        }
    
    async def count_users_in_radius(self, lat: float, lng: float, radius: int) -> int:
        """Count users within radius of a location"""
        try:
            bbox = self.calculate_bounding_box(lat, lng, radius)
            
            async with get_mysql_session() as session:
                # Query users with recent GPS locations within bounding box
                result = await session.execute(
                    """
                    SELECT COUNT(DISTINCT ul.user_id)
                    FROM user_locations ul
                    INNER JOIN (
                        SELECT user_id, MAX(recorded_at) as latest_time
                        FROM user_locations
                        WHERE recorded_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
                        GROUP BY user_id
                    ) latest ON ul.user_id = latest.user_id AND ul.recorded_at = latest.latest_time
                    WHERE ST_Y(ul.location) BETWEEN %s AND %s
                    AND ST_X(ul.location) BETWEEN %s AND %s
                    """,
                    (bbox["south"], bbox["north"], bbox["west"], bbox["east"])
                )
                
                count = result.fetchone()[0] or 0
                
                # Filter by actual distance (more precise)
                if count > 0:
                    # Get actual locations for distance calculation
                    locations_result = await session.execute(
                        """
                        SELECT ul.user_id, ST_Y(ul.location) as lat, ST_X(ul.location) as lng
                        FROM user_locations ul
                        INNER JOIN (
                            SELECT user_id, MAX(recorded_at) as latest_time
                            FROM user_locations
                            WHERE recorded_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
                            GROUP BY user_id
                        ) latest ON ul.user_id = latest.user_id AND ul.recorded_at = latest.latest_time
                        WHERE ST_Y(ul.location) BETWEEN %s AND %s
                        AND ST_X(ul.location) BETWEEN %s AND %s
                        """,
                        (bbox["south"], bbox["north"], bbox["west"], bbox["east"])
                    )
                    
                    locations = locations_result.fetchall()
                    accurate_count = 0
                    
                    for user_id, user_lat, user_lng in locations:
                        distance = self.calculate_distance(lat, lng, float(user_lat), float(user_lng))
                        if distance <= radius:
                            accurate_count += 1
                    
                    return accurate_count
                
                return count
                
        except Exception as e:
            APILogger.log_error(e, "LocationService.count_users_in_radius")
            return 0
    
    async def get_users_in_radius(self, lat: float, lng: float, radius: int) -> List[Dict[str, Any]]:
        """Get users within radius of a location"""
        try:
            bbox = self.calculate_bounding_box(lat, lng, radius)
            
            async with get_mysql_session() as session:
                result = await session.execute(
                    """
                    SELECT ul.user_id, ST_Y(ul.location) as lat, ST_X(ul.location) as lng,
                           ul.recorded_at, ul.accuracy, u.email
                    FROM user_locations ul
                    INNER JOIN users u ON ul.user_id = u.id
                    INNER JOIN (
                        SELECT user_id, MAX(recorded_at) as latest_time
                        FROM user_locations
                        WHERE recorded_at >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
                        GROUP BY user_id
                    ) latest ON ul.user_id = latest.user_id AND ul.recorded_at = latest.latest_time
                    WHERE ST_Y(ul.location) BETWEEN %s AND %s
                    AND ST_X(ul.location) BETWEEN %s AND %s
                    """,
                    (bbox["south"], bbox["north"], bbox["west"], bbox["east"])
                )
                
                rows = result.fetchall()
                users_in_radius = []
                
                for row in rows:
                    user_id, user_lat, user_lng, recorded_at, accuracy, email = row
                    distance = self.calculate_distance(lat, lng, float(user_lat), float(user_lng))
                    
                    if distance <= radius:
                        users_in_radius.append({
                            "user_id": user_id,
                            "location": {"lat": float(user_lat), "lng": float(user_lng)},
                            "distance": distance,
                            "recorded_at": recorded_at,
                            "accuracy": float(accuracy) if accuracy else None,
                            "email": email
                        })
                
                # Sort by distance
                users_in_radius.sort(key=lambda x: x["distance"])
                return users_in_radius
                
        except Exception as e:
            APILogger.log_error(e, "LocationService.get_users_in_radius")
            return []
    
    async def update_user_location(
        self, 
        user_id: int, 
        lat: float, 
        lng: float, 
        accuracy: Optional[float] = None,
        is_emergency: bool = False
    ) -> bool:
        """Update user's GPS location"""
        try:
            # Store in Supabase for real-time access
            supabase = get_supabase_client()
            
            location_data = {
                "user_id": user_id,
                "location": f"({lat},{lng})",
                "accuracy": accuracy,
                "recorded_at": datetime.utcnow().isoformat(),
                "is_emergency": is_emergency
            }
            
            await supabase.table('user_locations').insert(location_data).execute()
            
            # Also store in MySQL for historical tracking
            async with get_mysql_session() as session:
                await session.execute(
                    """
                    INSERT INTO user_locations (user_id, location_lat, location_lng, accuracy, recorded_at, is_emergency)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (user_id, lat, lng, accuracy, datetime.utcnow(), is_emergency)
                )
                await session.commit()
            
            return True
            
        except Exception as e:
            APILogger.log_error(e, "LocationService.update_user_location")
            return False
    
    async def get_user_location(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user's latest location"""
        try:
            supabase = get_supabase_client()
            
            result = await supabase.table('user_locations').select('*').eq('user_id', user_id).order('recorded_at', desc=True).limit(1).execute()
            
            if result.data:
                location_data = result.data[0]
                lat, lng = self.parse_point(location_data['location'])
                
                return {
                    "user_id": user_id,
                    "lat": lat,
                    "lng": lng,
                    "accuracy": location_data.get('accuracy'),
                    "recorded_at": location_data['recorded_at'],
                    "is_emergency": location_data.get('is_emergency', False)
                }
            
            return None
            
        except Exception as e:
            APILogger.log_error(e, "LocationService.get_user_location")
            return None
    
    def parse_point(self, point_str: str) -> Tuple[float, float]:
        """Parse PostGIS POINT string to coordinates"""
        try:
            # Remove parentheses and split
            coords = point_str.strip('()').split(',')
            return float(coords[0]), float(coords[1])
        except:
            return 0.0, 0.0
    
    async def search_locations(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for locations by name"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    "https://maps.googleapis.com/maps/api/place/textsearch/json",
                    params={
                        "query": query,
                        "key": self.google_api_key,
                        "type": "locality|administrative_area_level_1|country"
                    }
                )
                
                if response.status_code != 200:
                    return []
                
                data = response.json()
                results = []
                
                for result in data.get("results", [])[:limit]:
                    location = result["geometry"]["location"]
                    results.append({
                        "name": result["name"],
                        "formatted_address": result.get("formatted_address", ""),
                        "lat": location["lat"],
                        "lng": location["lng"],
                        "place_id": result.get("place_id"),
                        "types": result.get("types", []),
                        "rating": result.get("rating")
                    })
                
                return results
                
        except Exception as e:
            APILogger.log_error(e, "LocationService.search_locations")
            return []