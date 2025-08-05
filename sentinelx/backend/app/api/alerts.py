"""
SentinelX Alerts API
Handles real-time disaster alerts, notifications, and alert management
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid
import json

# Core imports
from app.core.security import get_current_user, require_permission
from app.core.database import get_mysql_session, get_supabase_client, get_firestore_db
from app.core.exceptions import (
    RecordNotFoundError, AlertCreationError, AlertNotFoundError,
    ValidationError, InvalidCoordinatesError
)
from app.core.logging import APILogger, DisasterLogger
from app.core.config import settings

# Services
from app.services.location_service import LocationService
from app.services.notification_service import NotificationService
from app.services.websocket_manager import WebSocketManager

router = APIRouter()
location_service = LocationService()
notification_service = NotificationService()
websocket_manager = WebSocketManager()

# Pydantic models
class AlertCreate(BaseModel):
    type: str  # 'flood', 'heatwave', 'earthquake', etc.
    severity: str  # 'low', 'medium', 'high', 'critical'
    message: str
    location_lat: float
    location_lng: float
    affected_radius: int  # meters
    expires_at: Optional[datetime] = None
    source: str = "manual"
    confidence: float = 1.0
    metadata: Optional[Dict[str, Any]] = None
    
    @validator('severity')
    def validate_severity(cls, v):
        if v not in ['low', 'medium', 'high', 'critical']:
            raise ValueError('Severity must be low, medium, high, or critical')
        return v
    
    @validator('type')
    def validate_alert_type(cls, v):
        allowed_types = ['flood', 'heatwave', 'earthquake', 'wildfire', 'cyclone', 'drought', 'landslide', 'misinformation', 'other']
        if v not in allowed_types:
            raise ValueError(f'Alert type must be one of: {", ".join(allowed_types)}')
        return v
    
    @validator('location_lat', 'location_lng')
    def validate_coordinates(cls, v, field):
        if field.name == 'location_lat' and not (-90 <= v <= 90):
            raise ValueError('Latitude must be between -90 and 90')
        if field.name == 'location_lng' and not (-180 <= v <= 180):
            raise ValueError('Longitude must be between -180 and 180')
        return v
    
    @validator('confidence')
    def validate_confidence(cls, v):
        if not (0.0 <= v <= 1.0):
            raise ValueError('Confidence must be between 0.0 and 1.0')
        return v

class AlertUpdate(BaseModel):
    severity: Optional[str] = None
    message: Optional[str] = None
    is_active: Optional[bool] = None
    confidence: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None

class AlertResponse(BaseModel):
    id: str
    type: str
    severity: str
    message: str
    location_lat: float
    location_lng: float
    affected_radius: int
    confidence: float
    source: str
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]]
    acknowledged_count: int
    affected_users_estimate: int

class AlertQuery(BaseModel):
    lat: float
    lng: float
    radius: int = 50000  # 50km default
    types: Optional[List[str]] = None
    severity: Optional[List[str]] = None
    active_only: bool = True
    limit: int = 50

# Alert management endpoints
@router.post("/", response_model=AlertResponse)
async def create_alert(
    alert_data: AlertCreate,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(require_permission("create_alerts"))
):
    """Create a new disaster alert"""
    
    try:
        alert_id = str(uuid.uuid4())
        
        # Set default expiry if not provided
        if not alert_data.expires_at:
            alert_data.expires_at = datetime.utcnow() + timedelta(hours=settings.ALERT_EXPIRY_HOURS)
        
        # Store in both MySQL and Supabase for redundancy
        async with get_mysql_session() as mysql_session:
            # Insert into MySQL
            await mysql_session.execute(
                """
                INSERT INTO disaster_events 
                (id, type, location_lat, location_lng, affected_radius, severity, 
                 confidence, status, source, description, started_at, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    alert_id, alert_data.type, alert_data.location_lat, alert_data.location_lng,
                    alert_data.affected_radius, alert_data.severity, alert_data.confidence,
                    'active', alert_data.source, alert_data.message,
                    datetime.utcnow(), datetime.utcnow()
                )
            )
            await mysql_session.commit()
        
        # Store in Supabase for real-time features
        supabase = get_supabase_client()
        supabase_data = {
            "id": alert_id,
            "type": alert_data.type,
            "severity": alert_data.severity,
            "message": alert_data.message,
            "location": f"({alert_data.location_lat},{alert_data.location_lng})",
            "affected_radius": alert_data.affected_radius,
            "confidence": alert_data.confidence,
            "source": alert_data.source,
            "is_active": True,
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": alert_data.expires_at.isoformat(),
            "created_by": int(current_user.get('user_id', 0)),
            "region": {
                "center": {"lat": alert_data.location_lat, "lng": alert_data.location_lng},
                "radius": alert_data.affected_radius
            }
        }
        
        await supabase.table('alerts').insert(supabase_data).execute()
        
        # Estimate affected users
        affected_users = await location_service.count_users_in_radius(
            alert_data.location_lat,
            alert_data.location_lng,
            alert_data.affected_radius
        )
        
        # Log alert creation
        DisasterLogger.log_alert_created(
            alert_id=alert_id,
            alert_type=alert_data.type,
            severity=alert_data.severity,
            location={"lat": alert_data.location_lat, "lng": alert_data.location_lng}
        )
        
        # Send notifications in background
        background_tasks.add_task(
            notification_service.dispatch_alert_notifications,
            alert_id,
            alert_data.dict(),
            affected_users
        )
        
        # Broadcast via WebSocket
        await websocket_manager.broadcast_alert(alert_id, supabase_data)
        
        return AlertResponse(
            id=alert_id,
            type=alert_data.type,
            severity=alert_data.severity,
            message=alert_data.message,
            location_lat=alert_data.location_lat,
            location_lng=alert_data.location_lng,
            affected_radius=alert_data.affected_radius,
            confidence=alert_data.confidence,
            source=alert_data.source,
            is_active=True,
            created_at=datetime.utcnow(),
            expires_at=alert_data.expires_at,
            metadata=alert_data.metadata,
            acknowledged_count=0,
            affected_users_estimate=affected_users
        )
        
    except Exception as e:
        APILogger.log_error(e, "/alerts/")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create alert"
        )

@router.get("/active", response_model=List[AlertResponse])
async def get_active_alerts(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"), 
    radius: int = Query(50000, description="Search radius in meters"),
    types: Optional[str] = Query(None, description="Comma-separated alert types"),
    severity: Optional[str] = Query(None, description="Comma-separated severity levels"),
    limit: int = Query(50, le=100, description="Maximum number of alerts to return"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get active alerts near a location"""
    
    try:
        # Validate coordinates
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise InvalidCoordinatesError(lat, lng)
        
        # Parse filters
        type_filter = types.split(',') if types else None
        severity_filter = severity.split(',') if severity else None
        
        # Query Supabase for real-time data
        supabase = get_supabase_client()
        
        # Build query
        query = supabase.table('alerts').select('*').eq('is_active', True)
        
        # Apply filters
        if type_filter:
            query = query.in_('type', type_filter)
        
        if severity_filter:
            query = query.in_('severity', severity_filter)
        
        # Execute query
        result = await query.limit(limit).execute()
        
        alerts = []
        for alert_data in result.data:
            # Calculate distance to filter by radius
            alert_lat, alert_lng = location_service.parse_point(alert_data['location'])
            distance = location_service.calculate_distance(lat, lng, alert_lat, alert_lng)
            
            if distance <= radius:
                # Get acknowledgment count
                ack_count = await get_alert_acknowledgments(alert_data['id'])
                
                alerts.append(AlertResponse(
                    id=alert_data['id'],
                    type=alert_data['type'],
                    severity=alert_data['severity'],
                    message=alert_data['message'],
                    location_lat=alert_lat,
                    location_lng=alert_lng,
                    affected_radius=alert_data['affected_radius'],
                    confidence=alert_data['confidence'],
                    source=alert_data['source'],
                    is_active=alert_data['is_active'],
                    created_at=datetime.fromisoformat(alert_data['created_at'].replace('Z', '+00:00')),
                    expires_at=datetime.fromisoformat(alert_data['expires_at'].replace('Z', '+00:00')) if alert_data['expires_at'] else None,
                    metadata=alert_data.get('region', {}),
                    acknowledged_count=ack_count,
                    affected_users_estimate=await location_service.count_users_in_radius(
                        alert_lat, alert_lng, alert_data['affected_radius']
                    )
                ))
        
        # Sort by severity and distance
        severity_order = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
        alerts.sort(key=lambda x: (
            -severity_order.get(x.severity, 0),
            location_service.calculate_distance(lat, lng, x.location_lat, x.location_lng)
        ))
        
        return alerts[:limit]
        
    except Exception as e:
        APILogger.log_error(e, "/alerts/active")
        if isinstance(e, InvalidCoordinatesError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get active alerts"
        )

@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get specific alert by ID"""
    
    try:
        supabase = get_supabase_client()
        result = await supabase.table('alerts').select('*').eq('id', alert_id).single().execute()
        
        if not result.data:
            raise AlertNotFoundError(alert_id)
        
        alert_data = result.data
        alert_lat, alert_lng = location_service.parse_point(alert_data['location'])
        
        # Get acknowledgment count
        ack_count = await get_alert_acknowledgments(alert_id)
        
        return AlertResponse(
            id=alert_data['id'],
            type=alert_data['type'],
            severity=alert_data['severity'],
            message=alert_data['message'],
            location_lat=alert_lat,
            location_lng=alert_lng,
            affected_radius=alert_data['affected_radius'],
            confidence=alert_data['confidence'],
            source=alert_data['source'],
            is_active=alert_data['is_active'],
            created_at=datetime.fromisoformat(alert_data['created_at'].replace('Z', '+00:00')),
            expires_at=datetime.fromisoformat(alert_data['expires_at'].replace('Z', '+00:00')) if alert_data['expires_at'] else None,
            metadata=alert_data.get('region', {}),
            acknowledged_count=ack_count,
            affected_users_estimate=await location_service.count_users_in_radius(
                alert_lat, alert_lng, alert_data['affected_radius']
            )
        )
        
    except Exception as e:
        APILogger.log_error(e, f"/alerts/{alert_id}")
        if isinstance(e, AlertNotFoundError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get alert"
        )

@router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: str,
    alert_update: AlertUpdate,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(require_permission("create_alerts"))
):
    """Update an existing alert"""
    
    try:
        supabase = get_supabase_client()
        
        # Check if alert exists
        existing_result = await supabase.table('alerts').select('*').eq('id', alert_id).single().execute()
        if not existing_result.data:
            raise AlertNotFoundError(alert_id)
        
        # Build update data
        update_data = {"updated_at": datetime.utcnow().isoformat()}
        
        if alert_update.severity is not None:
            update_data["severity"] = alert_update.severity
        
        if alert_update.message is not None:
            update_data["message"] = alert_update.message
        
        if alert_update.is_active is not None:
            update_data["is_active"] = alert_update.is_active
        
        if alert_update.confidence is not None:
            update_data["confidence"] = alert_update.confidence
        
        if alert_update.metadata is not None:
            update_data["region"] = {**existing_result.data.get('region', {}), **alert_update.metadata}
        
        # Update in Supabase
        result = await supabase.table('alerts').update(update_data).eq('id', alert_id).execute()
        
        # Update in MySQL
        async with get_mysql_session() as mysql_session:
            mysql_updates = []
            mysql_values = []
            
            if alert_update.severity:
                mysql_updates.append("severity = %s")
                mysql_values.append(alert_update.severity)
            
            if alert_update.message:
                mysql_updates.append("description = %s")
                mysql_values.append(alert_update.message)
            
            if alert_update.is_active is not None:
                status_value = 'active' if alert_update.is_active else 'resolved'
                mysql_updates.append("status = %s")
                mysql_values.append(status_value)
                
                if not alert_update.is_active:
                    mysql_updates.append("ended_at = %s")
                    mysql_values.append(datetime.utcnow())
            
            if mysql_updates:
                mysql_values.append(alert_id)
                await mysql_session.execute(
                    f"UPDATE disaster_events SET {', '.join(mysql_updates)} WHERE id = %s",
                    tuple(mysql_values)
                )
                await mysql_session.commit()
        
        # Broadcast update via WebSocket
        await websocket_manager.broadcast_alert_update(alert_id, update_data)
        
        # If alert was deactivated, notify users
        if alert_update.is_active is False:
            background_tasks.add_task(
                notification_service.send_alert_resolution_notification,
                alert_id
            )
        
        # Return updated alert
        return await get_alert(alert_id, current_user)
        
    except Exception as e:
        APILogger.log_error(e, f"/alerts/{alert_id}")
        if isinstance(e, AlertNotFoundError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update alert"
        )

@router.delete("/{alert_id}")
async def delete_alert(
    alert_id: str,
    current_user: Dict[str, Any] = Depends(require_permission("delete_alerts"))
):
    """Delete an alert (admin only)"""
    
    try:
        supabase = get_supabase_client()
        
        # Check if alert exists
        existing_result = await supabase.table('alerts').select('*').eq('id', alert_id).single().execute()
        if not existing_result.data:
            raise AlertNotFoundError(alert_id)
        
        # Soft delete in Supabase
        await supabase.table('alerts').update({
            "is_active": False,
            "deleted_at": datetime.utcnow().isoformat()
        }).eq('id', alert_id).execute()
        
        # Update MySQL
        async with get_mysql_session() as mysql_session:
            await mysql_session.execute(
                "UPDATE disaster_events SET status = 'deleted', ended_at = %s WHERE id = %s",
                (datetime.utcnow(), alert_id)
            )
            await mysql_session.commit()
        
        # Broadcast deletion via WebSocket
        await websocket_manager.broadcast_alert_deletion(alert_id)
        
        return {"message": "Alert deleted successfully"}
        
    except Exception as e:
        APILogger.log_error(e, f"/alerts/{alert_id}")
        if isinstance(e, AlertNotFoundError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete alert"
        )

@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Acknowledge an alert (user has seen it)"""
    
    try:
        user_id = current_user['user_id']
        
        # Check if alert exists
        supabase = get_supabase_client()
        alert_result = await supabase.table('alerts').select('*').eq('id', alert_id).single().execute()
        
        if not alert_result.data:
            raise AlertNotFoundError(alert_id)
        
        # Check if already acknowledged
        existing_ack = await supabase.table('notifications_sent').select('*').eq('alert_id', alert_id).eq('user_id', user_id).execute()
        
        if existing_ack.data:
            # Update acknowledgment
            await supabase.table('notifications_sent').update({
                "acknowledged_at": datetime.utcnow().isoformat(),
                "status": "acknowledged"
            }).eq('alert_id', alert_id).eq('user_id', user_id).execute()
        else:
            # Create acknowledgment record
            await supabase.table('notifications_sent').insert({
                "user_id": user_id,
                "alert_id": alert_id,
                "channel": "app",
                "status": "acknowledged",
                "sent_at": datetime.utcnow().isoformat(),
                "acknowledged_at": datetime.utcnow().isoformat()
            }).execute()
        
        return {"message": "Alert acknowledged successfully"}
        
    except Exception as e:
        APILogger.log_error(e, f"/alerts/{alert_id}/acknowledge")
        if isinstance(e, AlertNotFoundError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge alert"
        )

@router.get("/stats/summary")
async def get_alert_stats(
    hours: int = Query(24, description="Hours to look back for statistics"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get alert statistics summary"""
    
    try:
        since = datetime.utcnow() - timedelta(hours=hours)
        
        async with get_mysql_session() as session:
            # Get alert counts by type and severity
            stats_result = await session.execute(
                """
                SELECT 
                    type,
                    severity,
                    status,
                    COUNT(*) as count
                FROM disaster_events 
                WHERE created_at >= %s
                GROUP BY type, severity, status
                ORDER BY count DESC
                """,
                (since,)
            )
            
            stats_rows = stats_result.fetchall()
            
            # Get total active alerts
            active_result = await session.execute(
                "SELECT COUNT(*) FROM disaster_events WHERE status = 'active'",
            )
            active_count = active_result.fetchone()[0]
            
            # Get average response time
            response_result = await session.execute(
                """
                SELECT AVG(TIMESTAMPDIFF(MINUTE, created_at, ended_at)) as avg_response_minutes
                FROM disaster_events 
                WHERE ended_at IS NOT NULL AND created_at >= %s
                """,
                (since,)
            )
            avg_response = response_result.fetchone()[0] or 0
            
            return {
                "period_hours": hours,
                "active_alerts": active_count,
                "average_response_time_minutes": float(avg_response),
                "alert_breakdown": [
                    {
                        "type": row[0],
                        "severity": row[1],
                        "status": row[2],
                        "count": row[3]
                    }
                    for row in stats_rows
                ]
            }
        
    except Exception as e:
        APILogger.log_error(e, "/alerts/stats/summary")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get alert statistics"
        )

# Helper functions
async def get_alert_acknowledgments(alert_id: str) -> int:
    """Get count of alert acknowledgments"""
    try:
        supabase = get_supabase_client()
        result = await supabase.table('notifications_sent').select('id').eq('alert_id', alert_id).eq('status', 'acknowledged').execute()
        return len(result.data)
    except:
        return 0