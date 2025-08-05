"""
SentinelX Authentication API
Handles user registration, login, and token management
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import uuid

# Core imports
from app.core.config import settings
from app.core.security import (
    get_password_hash, verify_password, create_access_token,
    get_current_user, PasswordValidator, InputValidator,
    FirebaseAuth
)
from app.core.database import get_mysql_session, get_firestore_db
from app.core.exceptions import (
    AuthenticationError, ValidationError, DuplicateRecordError,
    RecordNotFoundError
)
from app.core.logging import SecurityLogger, APILogger

# Models
from app.models.user import User, UserPreferences
from app.services.notification_service import NotificationService

router = APIRouter()
security = HTTPBearer()

# Pydantic models for request/response
class UserRegistration(BaseModel):
    email: EmailStr
    password: str
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    language: str = "en"
    gps_enabled: bool = True
    
    @validator('password')
    def validate_password_strength(cls, v):
        validation = PasswordValidator.validate_password(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v
    
    @validator('phone')
    def validate_phone_number(cls, v):
        if v and not InputValidator.validate_phone(v):
            raise ValueError('Invalid phone number format')
        return v

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False

class FirebaseAuth(BaseModel):
    firebase_token: str
    device_info: Optional[Dict[str, Any]] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user_id: str
    email: str

class UserProfile(BaseModel):
    user_id: str
    email: str
    phone: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    language: str
    gps_enabled: bool
    created_at: datetime
    last_seen: Optional[datetime]
    stats: Dict[str, Any]

class UpdateProfile(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    language: Optional[str] = None
    
    @validator('phone')
    def validate_phone_number(cls, v):
        if v and not InputValidator.validate_phone(v):
            raise ValueError('Invalid phone number format')
        return v

class UpdatePreferences(BaseModel):
    regions: Optional[List[str]] = None
    alert_types: Optional[List[str]] = None
    frequency: Optional[str] = None
    gps_enabled: Optional[bool] = None
    notification_channels: Optional[Dict[str, bool]] = None
    
    @validator('frequency')
    def validate_frequency(cls, v):
        if v and v not in ['instant', 'hourly', 'daily']:
            raise ValueError('Frequency must be instant, hourly, or daily')
        return v

class ChangePassword(BaseModel):
    current_password: str
    new_password: str
    
    @validator('new_password')
    def validate_password_strength(cls, v):
        validation = PasswordValidator.validate_password(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v

# Authentication endpoints
@router.post("/register", response_model=TokenResponse)
async def register_user(
    user_data: UserRegistration,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Register a new user"""
    
    try:
        async with get_mysql_session() as session:
            # Check if user already exists
            existing_user = await session.execute(
                "SELECT id FROM users WHERE email = %s",
                (user_data.email,)
            )
            
            if existing_user.fetchone():
                raise DuplicateRecordError("User", "email", user_data.email)
            
            # Create user
            user_uid = str(uuid.uuid4())
            hashed_password = get_password_hash(user_data.password)
            
            # Insert user into database
            await session.execute(
                """
                INSERT INTO users (uid, email, phone, password_hash, first_name, last_name, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_uid,
                    user_data.email,
                    user_data.phone,
                    hashed_password,
                    user_data.first_name,
                    user_data.last_name,
                    datetime.utcnow()
                )
            )
            
            # Get user ID
            user_result = await session.execute(
                "SELECT id FROM users WHERE uid = %s",
                (user_uid,)
            )
            user_id = user_result.fetchone()[0]
            
            # Create user preferences
            await session.execute(
                """
                INSERT INTO user_preferences (user_id, language, gps_enabled, frequency, regions, alert_types, notification_channels)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    user_data.language,
                    user_data.gps_enabled,
                    'instant',
                    '[]',  # Default empty regions
                    '["flood", "heatwave", "earthquake", "wildfire"]',  # Default alert types
                    '{"email": true, "sms": false, "push": true}'  # Default notification channels
                )
            )
            
            await session.commit()
            
            # Create access token
            access_token = create_access_token(
                data={
                    "sub": user_uid,
                    "email": user_data.email,
                    "roles": ["user"]
                },
                expires_delta=timedelta(hours=settings.JWT_EXPIRATION_HOURS)
            )
            
            # Log successful registration
            SecurityLogger.log_auth_attempt(
                user_id=user_uid,
                success=True,
                ip=request.client.host,
                user_agent=request.headers.get("user-agent")
            )
            
            # Send welcome email (background task)
            notification_service = NotificationService()
            background_tasks.add_task(
                notification_service.send_welcome_email,
                user_data.email,
                user_data.first_name or "User"
            )
            
            return TokenResponse(
                access_token=access_token,
                token_type="bearer",
                expires_in=settings.JWT_EXPIRATION_HOURS * 3600,
                user_id=user_uid,
                email=user_data.email
            )
            
    except Exception as e:
        APILogger.log_error(e, "/auth/register")
        if isinstance(e, (DuplicateRecordError, ValidationError)):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.post("/login", response_model=TokenResponse)
async def login_user(
    user_credentials: UserLogin,
    request: Request
):
    """Authenticate user and return access token"""
    
    try:
        async with get_mysql_session() as session:
            # Get user from database
            user_result = await session.execute(
                """
                SELECT uid, email, password_hash, first_name, last_name
                FROM users 
                WHERE email = %s AND deleted_at IS NULL
                """,
                (user_credentials.email,)
            )
            
            user_row = user_result.fetchone()
            if not user_row:
                SecurityLogger.log_auth_attempt(
                    user_id="unknown",
                    success=False,
                    ip=request.client.host,
                    user_agent=request.headers.get("user-agent")
                )
                raise AuthenticationError("Invalid email or password")
            
            user_uid, email, password_hash, first_name, last_name = user_row
            
            # Verify password
            if not verify_password(user_credentials.password, password_hash):
                SecurityLogger.log_auth_attempt(
                    user_id=user_uid,
                    success=False,
                    ip=request.client.host,
                    user_agent=request.headers.get("user-agent")
                )
                raise AuthenticationError("Invalid email or password")
            
            # Update last login time
            await session.execute(
                "UPDATE users SET last_login = %s WHERE uid = %s",
                (datetime.utcnow(), user_uid)
            )
            await session.commit()
            
            # Create access token
            token_expires = timedelta(
                hours=settings.JWT_EXPIRATION_HOURS * (7 if user_credentials.remember_me else 1)
            )
            
            access_token = create_access_token(
                data={
                    "sub": user_uid,
                    "email": email,
                    "roles": ["user"],
                    "name": f"{first_name or ''} {last_name or ''}".strip()
                },
                expires_delta=token_expires
            )
            
            # Log successful login
            SecurityLogger.log_auth_attempt(
                user_id=user_uid,
                success=True,
                ip=request.client.host,
                user_agent=request.headers.get("user-agent")
            )
            
            return TokenResponse(
                access_token=access_token,
                token_type="bearer",
                expires_in=int(token_expires.total_seconds()),
                user_id=user_uid,
                email=email
            )
            
    except Exception as e:
        APILogger.log_error(e, "/auth/login")
        if isinstance(e, AuthenticationError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@router.post("/firebase-auth", response_model=TokenResponse)
async def firebase_authentication(
    firebase_data: FirebaseAuth,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Authenticate user with Firebase token"""
    
    try:
        # Verify Firebase token
        firebase_user = await FirebaseAuth.verify_firebase_token(firebase_data.firebase_token)
        if not firebase_user:
            raise AuthenticationError("Invalid Firebase token")
        
        firebase_uid = firebase_user.get('uid')
        firebase_email = firebase_user.get('email')
        
        async with get_mysql_session() as session:
            # Check if user exists
            user_result = await session.execute(
                "SELECT uid, email FROM users WHERE firebase_uid = %s OR email = %s",
                (firebase_uid, firebase_email)
            )
            
            user_row = user_result.fetchone()
            
            if user_row:
                # User exists - update Firebase UID if needed
                user_uid, email = user_row
                
                await session.execute(
                    "UPDATE users SET firebase_uid = %s, last_login = %s WHERE uid = %s",
                    (firebase_uid, datetime.utcnow(), user_uid)
                )
                await session.commit()
                
            else:
                # Create new user from Firebase data
                user_uid = str(uuid.uuid4())
                
                await session.execute(
                    """
                    INSERT INTO users (uid, firebase_uid, email, first_name, last_name, created_at, last_login)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user_uid,
                        firebase_uid,
                        firebase_email,
                        firebase_user.get('name', '').split(' ')[0] if firebase_user.get('name') else None,
                        ' '.join(firebase_user.get('name', '').split(' ')[1:]) if firebase_user.get('name') and len(firebase_user.get('name', '').split(' ')) > 1 else None,
                        datetime.utcnow(),
                        datetime.utcnow()
                    )
                )
                
                # Get user ID and create default preferences
                user_id_result = await session.execute(
                    "SELECT id FROM users WHERE uid = %s",
                    (user_uid,)
                )
                user_id = user_id_result.fetchone()[0]
                
                await session.execute(
                    """
                    INSERT INTO user_preferences (user_id, language, gps_enabled, frequency, regions, alert_types, notification_channels)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        'en',
                        True,
                        'instant',
                        '[]',
                        '["flood", "heatwave", "earthquake", "wildfire"]',
                        '{"email": true, "sms": false, "push": true}'
                    )
                )
                
                await session.commit()
                
                # Send welcome email for new users
                notification_service = NotificationService()
                background_tasks.add_task(
                    notification_service.send_welcome_email,
                    firebase_email,
                    firebase_user.get('name', 'User')
                )
            
            # Create access token
            access_token = create_access_token(
                data={
                    "sub": user_uid,
                    "email": firebase_email,
                    "roles": ["user"],
                    "firebase_uid": firebase_uid
                }
            )
            
            # Log successful authentication
            SecurityLogger.log_auth_attempt(
                user_id=user_uid,
                success=True,
                ip=request.client.host,
                user_agent=request.headers.get("user-agent")
            )
            
            return TokenResponse(
                access_token=access_token,
                token_type="bearer",
                expires_in=settings.JWT_EXPIRATION_HOURS * 3600,
                user_id=user_uid,
                email=firebase_email
            )
            
    except Exception as e:
        APILogger.log_error(e, "/auth/firebase-auth")
        if isinstance(e, AuthenticationError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Firebase authentication failed"
        )

# User profile endpoints
@router.get("/profile", response_model=UserProfile)
async def get_user_profile(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get current user profile"""
    
    try:
        user_uid = current_user['user_id']
        
        async with get_mysql_session() as session:
            # Get user data
            user_result = await session.execute(
                """
                SELECT u.uid, u.email, u.phone, u.first_name, u.last_name, u.created_at, u.last_login,
                       p.language, p.gps_enabled
                FROM users u
                LEFT JOIN user_preferences p ON u.id = p.user_id
                WHERE u.uid = %s AND u.deleted_at IS NULL
                """,
                (user_uid,)
            )
            
            user_row = user_result.fetchone()
            if not user_row:
                raise RecordNotFoundError("User", user_uid)
            
            # Calculate user stats (reports submitted, alerts received, etc.)
            stats_result = await session.execute(
                """
                SELECT 
                    (SELECT COUNT(*) FROM reports WHERE user_id = u.id) as reports_submitted,
                    (SELECT COUNT(*) FROM notifications_sent WHERE user_id = u.id) as alerts_received,
                    (SELECT AVG(confidence) FROM reports WHERE user_id = u.id AND verified = 1) as accuracy_score
                FROM users u
                WHERE u.uid = %s
                """,
                (user_uid,)
            )
            
            stats_row = stats_result.fetchone()
            
            return UserProfile(
                user_id=user_row[0],
                email=user_row[1],
                phone=user_row[2],
                first_name=user_row[3],
                last_name=user_row[4],
                language=user_row[7] or 'en',
                gps_enabled=user_row[8] or False,
                created_at=user_row[5],
                last_seen=user_row[6],
                stats={
                    "reports_submitted": stats_row[0] or 0,
                    "alerts_received": stats_row[1] or 0,
                    "accuracy_score": float(stats_row[2] or 0.0),
                    "reputation_score": min((stats_row[0] or 0) * 10 + (stats_row[2] or 0) * 50, 100)
                }
            )
            
    except Exception as e:
        APILogger.log_error(e, "/auth/profile")
        if isinstance(e, RecordNotFoundError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user profile"
        )

@router.put("/profile")
async def update_user_profile(
    profile_data: UpdateProfile,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update user profile"""
    
    try:
        user_uid = current_user['user_id']
        
        async with get_mysql_session() as session:
            # Build update query dynamically
            update_fields = []
            update_values = []
            
            if profile_data.first_name is not None:
                update_fields.append("first_name = %s")
                update_values.append(profile_data.first_name)
            
            if profile_data.last_name is not None:
                update_fields.append("last_name = %s")
                update_values.append(profile_data.last_name)
            
            if profile_data.phone is not None:
                update_fields.append("phone = %s")
                update_values.append(profile_data.phone)
            
            if update_fields:
                update_fields.append("updated_at = %s")
                update_values.append(datetime.utcnow())
                update_values.append(user_uid)
                
                await session.execute(
                    f"UPDATE users SET {', '.join(update_fields)} WHERE uid = %s",
                    tuple(update_values)
                )
            
            # Update language preference
            if profile_data.language:
                await session.execute(
                    """
                    UPDATE user_preferences SET language = %s 
                    WHERE user_id = (SELECT id FROM users WHERE uid = %s)
                    """,
                    (profile_data.language, user_uid)
                )
            
            await session.commit()
            
            return {"message": "Profile updated successfully"}
            
    except Exception as e:
        APILogger.log_error(e, "/auth/profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )

@router.put("/preferences")
async def update_user_preferences(
    preferences: UpdatePreferences,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update user preferences"""
    
    try:
        user_uid = current_user['user_id']
        
        async with get_mysql_session() as session:
            # Build update query dynamically
            update_fields = []
            update_values = []
            
            if preferences.regions is not None:
                update_fields.append("regions = %s")
                update_values.append(json.dumps(preferences.regions))
            
            if preferences.alert_types is not None:
                update_fields.append("alert_types = %s")
                update_values.append(json.dumps(preferences.alert_types))
            
            if preferences.frequency is not None:
                update_fields.append("frequency = %s")
                update_values.append(preferences.frequency)
            
            if preferences.gps_enabled is not None:
                update_fields.append("gps_enabled = %s")
                update_values.append(preferences.gps_enabled)
            
            if preferences.notification_channels is not None:
                update_fields.append("notification_channels = %s")
                update_values.append(json.dumps(preferences.notification_channels))
            
            if update_fields:
                update_values.append(user_uid)
                
                await session.execute(
                    f"""
                    UPDATE user_preferences SET {', '.join(update_fields)}
                    WHERE user_id = (SELECT id FROM users WHERE uid = %s)
                    """,
                    tuple(update_values)
                )
                
                await session.commit()
            
            return {"message": "Preferences updated successfully"}
            
    except Exception as e:
        APILogger.log_error(e, "/auth/preferences")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update preferences"
        )

@router.post("/change-password")
async def change_password(
    password_data: ChangePassword,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Change user password"""
    
    try:
        user_uid = current_user['user_id']
        
        async with get_mysql_session() as session:
            # Get current password hash
            user_result = await session.execute(
                "SELECT password_hash FROM users WHERE uid = %s",
                (user_uid,)
            )
            
            user_row = user_result.fetchone()
            if not user_row or not user_row[0]:
                raise AuthenticationError("Current password verification failed")
            
            # Verify current password
            if not verify_password(password_data.current_password, user_row[0]):
                raise AuthenticationError("Current password is incorrect")
            
            # Update password
            new_password_hash = get_password_hash(password_data.new_password)
            await session.execute(
                "UPDATE users SET password_hash = %s, updated_at = %s WHERE uid = %s",
                (new_password_hash, datetime.utcnow(), user_uid)
            )
            
            await session.commit()
            
            # Log password change
            SecurityLogger.log_suspicious_activity(
                user_id=user_uid,
                activity="password_changed",
                details={"timestamp": datetime.utcnow().isoformat()}
            )
            
            return {"message": "Password changed successfully"}
            
    except Exception as e:
        APILogger.log_error(e, "/auth/change-password")
        if isinstance(e, AuthenticationError):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password"
        )

@router.post("/logout")
async def logout_user(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Logout user (client-side token invalidation)"""
    
    # Note: With JWT tokens, logout is typically handled client-side
    # In a production system, you might want to implement a token blacklist
    
    SecurityLogger.log_auth_attempt(
        user_id=current_user['user_id'],
        success=True,
        ip="logout",
        user_agent="logout"
    )
    
    return {"message": "Logged out successfully"}

@router.delete("/account")
async def delete_account(
    current_user: Dict[str, Any] = Depends(get_current_user),
    background_tasks: BackgroundTasks
):
    """Delete user account (soft delete)"""
    
    try:
        user_uid = current_user['user_id']
        
        async with get_mysql_session() as session:
            # Soft delete user account
            await session.execute(
                "UPDATE users SET deleted_at = %s WHERE uid = %s",
                (datetime.utcnow(), user_uid)
            )
            
            await session.commit()
            
            # Log account deletion
            SecurityLogger.log_suspicious_activity(
                user_id=user_uid,
                activity="account_deleted",
                details={"timestamp": datetime.utcnow().isoformat()}
            )
            
            # Send account deletion confirmation email (background task)
            notification_service = NotificationService()
            background_tasks.add_task(
                notification_service.send_account_deletion_confirmation,
                current_user.get('email', ''),
                user_uid
            )
            
            return {"message": "Account deleted successfully"}
            
    except Exception as e:
        APILogger.log_error(e, "/auth/account")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete account"
        )