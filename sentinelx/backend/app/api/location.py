"""
SentinelX Location Services API
Handles GPS tracking, geocoding, and location-based services
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid

# Core imports
from app.core.config import settings
from app.core.security import get_current_user
from app.core.database import get_supabase_client, get_mysql_session
from app.core.exceptions import ValidationError, RecordNotFoundError
from app.core.logging import APILogger

# Models
from app.models.user import User
from app.services.location_service import LocationService

router = APIRouter()
logger = APILogger(__name__)

# Pydantic models
class LocationUpdate(BaseModel):
    lat: float
    lng: float
    accuracy: Optional[float] = None
    altitude: Optional[float] = None
    speed: Optional[float] = None
    heading: Optional[float] = None
    is_emergency: bool = False
    battery_level: Optional[int] = None
    network_type: Optional[str] = None
    
    @validator('lat')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return v
    
    @validator('lng')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return v
    
    @validator('battery_level')
    def validate_battery(cls, v):
        if v is not None and not 0 <= v <= 100:
            raise ValueError('Battery level must be between 0 and 100')
        return v

class LocationResponse(BaseModel):
    id: str
    user_id: str
    location: Dict[str, float]
    accuracy: Optional[float]
    altitude: Optional[float]
    speed: Optional[float]
    heading: Optional[float]
    recorded_at: datetime
    is_emergency: bool
    battery_level: Optional[int]
    network_type: Optional[str]

class GeocodeRequest(BaseModel):
    query: str
    
    @validator('query')
    def validate_query(cls, v):
        if len(v.strip()) < 3:
            raise ValueError('Search query must be at least 3 characters')
        return v.strip()

class GeocodeResponse(BaseModel):
    address: str
    location: Dict[str, float]
    components: Dict[str, str]
    confidence: float
    type: str  # 'street', 'city', 'country', etc.

class ReverseGeocodeResponse(BaseModel):
    address: str
    components: Dict[str, str]
    location: Dict[str, float]

class NearbyUsersRequest(BaseModel):
    lat: float
    lng: float
    radius: int = 1000  # meters
    include_emergency_only: bool = False
    
    @validator('lat')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return v
    
    @validator('lng')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return v
    
    @validator('radius')
    def validate_radius(cls, v):
        if not 100 <= v <= 50000:
            raise ValueError('Radius must be between 100 and 50000 meters')
        return v

class NearbyUserResponse(BaseModel):
    user_id: str
    distance: float  # meters
    last_seen: datetime
    is_emergency: bool
    location: Dict[str, float]  # Only if user allows sharing

# Endpoints
@router.post("/track", response_model=LocationResponse)
async def update_location(
    location_data: LocationUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Update user's GPS location"""
    try:
        # Generate location record ID
        location_id = str(uuid.uuid4())
        
        # Prepare location data for Supabase
        location_record = {
            "id": location_id,
            "user_id": current_user.id,
            "location": f"POINT({location_data.lng} {location_data.lat})",
            "accuracy": location_data.accuracy,
            "altitude": location_data.altitude,
            "speed": location_data.speed,
            "heading": location_data.heading,
            "recorded_at": datetime.utcnow().isoformat(),
            "is_emergency": location_data.is_emergency,
            "battery_level": location_data.battery_level,
            "network_type": location_data.network_type
        }
        
        # Insert into Supabase
        result = supabase.table('user_locations').insert(location_record).execute()
        
        if not result.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update location"
            )
        
        # Background tasks
        background_tasks.add_task(
            process_location_update, 
            current_user.id, 
            location_data.lat, 
            location_data.lng,
            location_data.is_emergency
        )
        
        logger.info(f"Location updated for user {current_user.id}: ({location_data.lat}, {location_data.lng})")
        
        return LocationResponse(
            id=location_id,
            user_id=str(current_user.id),
            location={"lat": location_data.lat, "lng": location_data.lng},
            accuracy=location_data.accuracy,
            altitude=location_data.altitude,
            speed=location_data.speed,
            heading=location_data.heading,
            recorded_at=datetime.utcnow(),
            is_emergency=location_data.is_emergency,
            battery_level=location_data.battery_level,
            network_type=location_data.network_type
        )
        
    except Exception as e:
        logger.error(f"Error updating location for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update location"
        )

@router.get("/current", response_model=Optional[LocationResponse])
async def get_current_location(
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get user's most recent location"""
    try:
        # Get most recent location from Supabase
        result = supabase.table('user_locations')\
            .select('*')\
            .eq('user_id', current_user.id)\
            .order('recorded_at', desc=True)\
            .limit(1)\
            .execute()
        
        if not result.data:
            return None
        
        location_record = result.data[0]
        
        # Parse location from PostGIS point
        location_parts = location_record['location'].replace('POINT(', '').replace(')', '').split()
        
        return LocationResponse(
            id=location_record['id'],
            user_id=str(location_record['user_id']),
            location={
                "lat": float(location_parts[1]),
                "lng": float(location_parts[0])
            },
            accuracy=location_record['accuracy'],
            altitude=location_record['altitude'],
            speed=location_record['speed'],
            heading=location_record['heading'],
            recorded_at=datetime.fromisoformat(location_record['recorded_at']),
            is_emergency=location_record['is_emergency'],
            battery_level=location_record['battery_level'],
            network_type=location_record['network_type']
        )
        
    except Exception as e:
        logger.error(f"Error getting current location for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get current location"
        )

@router.post("/geocode", response_model=List[GeocodeResponse])
async def geocode_address(
    request: GeocodeRequest,
    current_user: User = Depends(get_current_user)
):
    """Convert address to coordinates"""
    try:
        # Use LocationService to geocode
        location_service = LocationService()
        results = await location_service.geocode(request.query)
        
        geocode_results = []
        for result in results:
            geocode_results.append(GeocodeResponse(
                address=result['formatted_address'],
                location=result['location'],
                components=result['components'],
                confidence=result['confidence'],
                type=result['type']
            ))
        
        logger.info(f"Geocoded '{request.query}' for user {current_user.id}: {len(results)} results")
        
        return geocode_results
        
    except Exception as e:
        logger.error(f"Error geocoding '{request.query}': {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to geocode address"
        )

@router.get("/reverse-geocode/{lat}/{lng}", response_model=ReverseGeocodeResponse)
async def reverse_geocode(
    lat: float,
    lng: float,
    current_user: User = Depends(get_current_user)
):
    """Convert coordinates to address"""
    try:
        # Validate coordinates
        if not -90 <= lat <= 90:
            raise ValidationError("Invalid latitude")
        if not -180 <= lng <= 180:
            raise ValidationError("Invalid longitude")
        
        # Use LocationService to reverse geocode
        location_service = LocationService()
        result = await location_service.reverse_geocode(lat, lng)
        
        logger.info(f"Reverse geocoded ({lat}, {lng}) for user {current_user.id}")
        
        return ReverseGeocodeResponse(
            address=result['formatted_address'],
            components=result['components'],
            location={"lat": lat, "lng": lng}
        )
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error reverse geocoding ({lat}, {lng}): {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reverse geocode coordinates"
        )

@router.post("/nearby-users", response_model=List[NearbyUserResponse])
async def get_nearby_users(
    request: NearbyUsersRequest,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Find nearby users (for emergency situations)"""
    try:
        # Build query for nearby users
        query = supabase.rpc('nearby_users', {
            'center_lat': request.lat,
            'center_lng': request.lng,
            'radius_meters': request.radius,
            'requesting_user_id': current_user.id,
            'emergency_only': request.include_emergency_only
        })
        
        result = query.execute()
        
        nearby_users = []
        for user_data in result.data:
            # Parse location from PostGIS point
            location_parts = user_data['location'].replace('POINT(', '').replace(')', '').split()
            
            nearby_users.append(NearbyUserResponse(
                user_id=str(user_data['user_id']),
                distance=float(user_data['distance']),
                last_seen=datetime.fromisoformat(user_data['last_seen']),
                is_emergency=user_data['is_emergency'],
                location={
                    "lat": float(location_parts[1]),
                    "lng": float(location_parts[0])
                }
            ))
        
        logger.info(f"Found {len(nearby_users)} nearby users for user {current_user.id}")
        
        return nearby_users
        
    except Exception as e:
        logger.error(f"Error finding nearby users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to find nearby users"
        )

@router.get("/history", response_model=List[LocationResponse])
async def get_location_history(
    hours: int = 24,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get user's location history"""
    try:
        # Validate parameters
        if not 1 <= hours <= 168:  # Max 1 week
            raise ValidationError("Hours must be between 1 and 168")
        if not 1 <= limit <= 1000:
            raise ValidationError("Limit must be between 1 and 1000")
        
        # Calculate time threshold
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        
        # Query location history
        result = supabase.table('user_locations')\
            .select('*')\
            .eq('user_id', current_user.id)\
            .gte('recorded_at', time_threshold.isoformat())\
            .order('recorded_at', desc=True)\
            .limit(limit)\
            .execute()
        
        location_history = []
        for record in result.data:
            # Parse location from PostGIS point
            location_parts = record['location'].replace('POINT(', '').replace(')', '').split()
            
            location_history.append(LocationResponse(
                id=record['id'],
                user_id=str(record['user_id']),
                location={
                    "lat": float(location_parts[1]),
                    "lng": float(location_parts[0])
                },
                accuracy=record['accuracy'],
                altitude=record['altitude'],
                speed=record['speed'],
                heading=record['heading'],
                recorded_at=datetime.fromisoformat(record['recorded_at']),
                is_emergency=record['is_emergency'],
                battery_level=record['battery_level'],
                network_type=record['network_type']
            ))
        
        logger.info(f"Retrieved {len(location_history)} location records for user {current_user.id}")
        
        return location_history
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting location history for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get location history"
        )

@router.delete("/emergency-flag", response_model=Dict[str, str])
async def clear_emergency_flag(
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Clear emergency flag for user's current location"""
    try:
        # Update most recent location record
        result = supabase.table('user_locations')\
            .update({"is_emergency": False})\
            .eq('user_id', current_user.id)\
            .order('recorded_at', desc=True)\
            .limit(1)\
            .execute()
        
        logger.info(f"Emergency flag cleared for user {current_user.id}")
        
        return {
            "status": "success",
            "message": "Emergency flag cleared",
            "user_id": str(current_user.id)
        }
        
    except Exception as e:
        logger.error(f"Error clearing emergency flag for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear emergency flag"
        )

# Background tasks
async def process_location_update(user_id: int, lat: float, lng: float, is_emergency: bool):
    """Process location update - check for nearby disasters, send alerts if needed"""
    try:
        # TODO: Check for nearby disasters
        # TODO: Check proximity to other emergency situations
        # TODO: Update user's region preferences if moved significantly
        # TODO: Send emergency alerts if is_emergency flag is set
        
        if is_emergency:
            logger.warning(f"EMERGENCY LOCATION UPDATE: User {user_id} at ({lat}, {lng})")
            # TODO: Trigger emergency response protocols
        
        logger.info(f"Processed location update for user {user_id}")
        
    except Exception as e:
        logger.error(f"Error processing location update for user {user_id}: {e}")