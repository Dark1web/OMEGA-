"""
SentinelX Notifications API
Handles push notifications, SMS, email, and multi-channel messaging
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, timedelta
import uuid

# Core imports
from app.core.config import settings
from app.core.security import get_current_user
from app.core.database import get_supabase_client, get_mysql_session
from app.core.exceptions import ValidationError, RecordNotFoundError, PermissionDeniedError
from app.core.logging import APILogger

# Models
from app.models.user import User
from app.services.notification_service import NotificationService

router = APIRouter()
logger = APILogger(__name__)

# Pydantic models
class NotificationChannel(BaseModel):
    type: str  # 'sms', 'email', 'push', 'telegram'
    enabled: bool = True
    
    @validator('type')
    def validate_channel_type(cls, v):
        allowed_types = ['sms', 'email', 'push', 'telegram']
        if v not in allowed_types:
            raise ValueError(f'Channel type must be one of: {", ".join(allowed_types)}')
        return v

class NotificationPreferences(BaseModel):
    channels: List[NotificationChannel]
    quiet_hours: Optional[Dict[str, str]] = None  # {"start": "22:00", "end": "07:00"}
    emergency_override: bool = True
    frequency_limit: Optional[int] = None  # Max notifications per hour

class SendNotificationRequest(BaseModel):
    recipient_id: Optional[int] = None  # Specific user
    location_filter: Optional[Dict[str, Any]] = None  # Location-based
    user_filter: Optional[Dict[str, Any]] = None  # User criteria
    channels: List[str]
    priority: str = "medium"
    message: Dict[str, str]  # Multi-language messages
    expires_at: Optional[datetime] = None
    
    @validator('priority')
    def validate_priority(cls, v):
        allowed_priorities = ['low', 'medium', 'high', 'critical']
        if v not in allowed_priorities:
            raise ValueError(f'Priority must be one of: {", ".join(allowed_priorities)}')
        return v
    
    @validator('channels')
    def validate_channels(cls, v):
        allowed_channels = ['sms', 'email', 'push', 'telegram']
        for channel in v:
            if channel not in allowed_channels:
                raise ValueError(f'Channel must be one of: {", ".join(allowed_channels)}')
        return v

class BulkNotificationRequest(BaseModel):
    target_users: List[int]
    channels: List[str]
    priority: str = "medium"
    message: Dict[str, str]
    schedule_at: Optional[datetime] = None
    
    @validator('target_users')
    def validate_target_users(cls, v):
        if len(v) > 10000:
            raise ValueError('Cannot send to more than 10,000 users at once')
        return v

class NotificationResponse(BaseModel):
    id: str
    recipient_id: int
    channel: str
    status: str  # 'sent', 'delivered', 'failed', 'acknowledged'
    sent_at: datetime
    delivered_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    error_message: Optional[str]

class NotificationStats(BaseModel):
    total_sent: int
    total_delivered: int
    total_failed: int
    total_acknowledged: int
    delivery_rate: float
    acknowledgment_rate: float
    by_channel: Dict[str, Dict[str, int]]
    by_priority: Dict[str, Dict[str, int]]

class SubscriptionRequest(BaseModel):
    alert_types: List[str]
    regions: List[str]
    channels: List[str]
    frequency: str = "instant"
    
    @validator('frequency')
    def validate_frequency(cls, v):
        allowed_frequencies = ['instant', 'hourly', 'daily']
        if v not in allowed_frequencies:
            raise ValueError(f'Frequency must be one of: {", ".join(allowed_frequencies)}')
        return v

# Endpoints
@router.get("/preferences", response_model=NotificationPreferences)
async def get_notification_preferences(
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Get user's notification preferences"""
    try:
        # TODO: Query user preferences from MySQL
        # Placeholder data
        preferences = NotificationPreferences(
            channels=[
                NotificationChannel(type="email", enabled=True),
                NotificationChannel(type="push", enabled=True),
                NotificationChannel(type="sms", enabled=False),
                NotificationChannel(type="telegram", enabled=False)
            ],
            quiet_hours={"start": "22:00", "end": "07:00"},
            emergency_override=True,
            frequency_limit=10
        )
        
        logger.info(f"Retrieved notification preferences for user {current_user.id}")
        return preferences
        
    except Exception as e:
        logger.error(f"Error getting notification preferences for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification preferences"
        )

@router.put("/preferences", response_model=Dict[str, str])
async def update_notification_preferences(
    preferences: NotificationPreferences,
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Update user's notification preferences"""
    try:
        # TODO: Update user preferences in MySQL
        
        logger.info(f"Updated notification preferences for user {current_user.id}")
        
        return {
            "status": "success",
            "message": "Notification preferences updated",
            "user_id": str(current_user.id)
        }
        
    except Exception as e:
        logger.error(f"Error updating notification preferences for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification preferences"
        )

@router.post("/send", response_model=Dict[str, Any])
async def send_notification(
    notification_request: SendNotificationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Send notification to users (admin only)"""
    # Check admin permissions
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        notification_service = NotificationService()
        
        # Determine target users
        target_users = []
        if notification_request.recipient_id:
            target_users = [notification_request.recipient_id]
        elif notification_request.location_filter:
            # TODO: Query users by location
            target_users = await get_users_by_location(notification_request.location_filter)
        elif notification_request.user_filter:
            # TODO: Query users by criteria
            target_users = await get_users_by_criteria(notification_request.user_filter)
        else:
            raise ValidationError("Must specify recipient_id, location_filter, or user_filter")
        
        # Send notifications
        results = []
        for user_id in target_users:
            for channel in notification_request.channels:
                notification_id = str(uuid.uuid4())
                
                # Queue notification for sending
                background_tasks.add_task(
                    send_single_notification,
                    notification_id,
                    user_id,
                    channel,
                    notification_request.message,
                    notification_request.priority
                )
                
                results.append({
                    "notification_id": notification_id,
                    "user_id": user_id,
                    "channel": channel,
                    "status": "queued"
                })
        
        logger.info(f"Queued {len(results)} notifications from admin {current_user.id}")
        
        return {
            "status": "success",
            "message": f"Queued {len(results)} notifications",
            "notifications": results,
            "sent_by": str(current_user.id),
            "sent_at": datetime.utcnow().isoformat()
        }
        
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error sending notifications: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send notifications"
        )

@router.post("/send-bulk", response_model=Dict[str, Any])
async def send_bulk_notification(
    bulk_request: BulkNotificationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Send bulk notifications (admin only)"""
    # Check admin permissions
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # Schedule or send immediately
        if bulk_request.schedule_at and bulk_request.schedule_at > datetime.utcnow():
            # TODO: Schedule for later delivery
            pass
        else:
            # Send immediately
            results = []
            for user_id in bulk_request.target_users:
                for channel in bulk_request.channels:
                    notification_id = str(uuid.uuid4())
                    
                    background_tasks.add_task(
                        send_single_notification,
                        notification_id,
                        user_id,
                        channel,
                        bulk_request.message,
                        bulk_request.priority
                    )
                    
                    results.append({
                        "notification_id": notification_id,
                        "user_id": user_id,
                        "channel": channel
                    })
        
        total_notifications = len(bulk_request.target_users) * len(bulk_request.channels)
        
        logger.info(f"Queued {total_notifications} bulk notifications from admin {current_user.id}")
        
        return {
            "status": "success",
            "message": f"Queued {total_notifications} bulk notifications",
            "target_users": len(bulk_request.target_users),
            "channels": len(bulk_request.channels),
            "sent_by": str(current_user.id)
        }
        
    except Exception as e:
        logger.error(f"Error sending bulk notifications: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send bulk notifications"
        )

@router.get("/history", response_model=List[NotificationResponse])
async def get_notification_history(
    limit: int = 50,
    offset: int = 0,
    channel: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get user's notification history"""
    try:
        # Build query
        query = supabase.table('notifications_sent')\
            .select('*')\
            .eq('user_id', current_user.id)\
            .order('sent_at', desc=True)\
            .range(offset, offset + limit - 1)
        
        if channel:
            query = query.eq('channel', channel)
        if status:
            query = query.eq('status', status)
        
        result = query.execute()
        
        notifications = []
        for record in result.data:
            notifications.append(NotificationResponse(
                id=record['id'],
                recipient_id=record['user_id'],
                channel=record['channel'],
                status=record['status'],
                sent_at=datetime.fromisoformat(record['sent_at']),
                delivered_at=datetime.fromisoformat(record['delivered_at']) if record['delivered_at'] else None,
                acknowledged_at=datetime.fromisoformat(record['acknowledged_at']) if record['acknowledged_at'] else None,
                error_message=record['error_message']
            ))
        
        logger.info(f"Retrieved {len(notifications)} notification records for user {current_user.id}")
        
        return notifications
        
    except Exception as e:
        logger.error(f"Error getting notification history for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification history"
        )

@router.post("/{notification_id}/acknowledge", response_model=Dict[str, str])
async def acknowledge_notification(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Acknowledge a notification"""
    try:
        # Update notification status
        result = supabase.table('notifications_sent')\
            .update({
                "status": "acknowledged",
                "acknowledged_at": datetime.utcnow().isoformat()
            })\
            .eq('id', notification_id)\
            .eq('user_id', current_user.id)\
            .execute()
        
        if not result.data:
            raise RecordNotFoundError("Notification not found")
        
        logger.info(f"Notification {notification_id} acknowledged by user {current_user.id}")
        
        return {
            "status": "success",
            "message": "Notification acknowledged",
            "notification_id": notification_id
        }
        
    except RecordNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    except Exception as e:
        logger.error(f"Error acknowledging notification {notification_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge notification"
        )

@router.post("/subscribe", response_model=Dict[str, str])
async def subscribe_to_alerts(
    subscription: SubscriptionRequest,
    current_user: User = Depends(get_current_user),
    mysql_session = Depends(get_mysql_session)
):
    """Subscribe to alert notifications"""
    try:
        # TODO: Update user preferences in MySQL
        # Store subscription preferences
        
        logger.info(f"User {current_user.id} subscribed to alerts: {subscription.alert_types}")
        
        return {
            "status": "success",
            "message": "Successfully subscribed to alerts",
            "user_id": str(current_user.id),
            "alert_types": ", ".join(subscription.alert_types),
            "channels": ", ".join(subscription.channels)
        }
        
    except Exception as e:
        logger.error(f"Error subscribing user {current_user.id} to alerts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to subscribe to alerts"
        )

@router.get("/stats", response_model=NotificationStats)
async def get_notification_stats(
    days: int = 7,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get notification statistics (admin only)"""
    # Check admin permissions
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # Calculate date range
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # TODO: Query notification statistics from database
        # Placeholder stats
        stats = NotificationStats(
            total_sent=1250,
            total_delivered=1180,
            total_failed=45,
            total_acknowledged=890,
            delivery_rate=0.944,  # 94.4%
            acknowledgment_rate=0.754,  # 75.4%
            by_channel={
                "email": {"sent": 500, "delivered": 485, "failed": 15},
                "push": {"sent": 400, "delivered": 390, "failed": 10},
                "sms": {"sent": 300, "delivered": 285, "failed": 15},
                "telegram": {"sent": 50, "delivered": 20, "failed": 5}
            },
            by_priority={
                "critical": {"sent": 50, "delivered": 50, "failed": 0},
                "high": {"sent": 200, "delivered": 195, "failed": 5},
                "medium": {"sent": 800, "delivered": 760, "failed": 25},
                "low": {"sent": 200, "delivered": 175, "failed": 15}
            }
        )
        
        logger.info(f"Retrieved notification stats for admin {current_user.id}")
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting notification stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification statistics"
        )

# Background tasks and helper functions
async def send_single_notification(
    notification_id: str,
    user_id: int,
    channel: str,
    message: Dict[str, str],
    priority: str
):
    """Send a single notification"""
    try:
        notification_service = NotificationService()
        
        # Send notification based on channel
        success = False
        error_message = None
        
        if channel == "email":
            success = await notification_service.send_email(user_id, message, priority)
        elif channel == "sms":
            success = await notification_service.send_sms(user_id, message, priority)
        elif channel == "push":
            success = await notification_service.send_push_notification(user_id, message, priority)
        elif channel == "telegram":
            success = await notification_service.send_telegram_message(user_id, message, priority)
        
        # Update notification status in database
        # TODO: Store notification result in Supabase
        
        status_value = "delivered" if success else "failed"
        logger.info(f"Notification {notification_id} sent via {channel} to user {user_id}: {status_value}")
        
    except Exception as e:
        logger.error(f"Error sending notification {notification_id}: {e}")

async def get_users_by_location(location_filter: Dict[str, Any]) -> List[int]:
    """Get user IDs based on location criteria"""
    # TODO: Implement location-based user filtering
    return []

async def get_users_by_criteria(user_filter: Dict[str, Any]) -> List[int]:
    """Get user IDs based on user criteria"""
    # TODO: Implement user criteria filtering
    return []