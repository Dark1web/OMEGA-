"""
SentinelX User Models
Data models for user-related entities
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Text, DECIMAL, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

Base = declarative_base()

# SQLAlchemy Models (for MySQL)
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    uid = Column(String(128), unique=True, index=True)  # Firebase UID
    email = Column(String(255), unique=True, index=True)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    preferences = relationship("UserPreferences", back_populates="user", uselist=False)
    
    @property
    def is_admin(self) -> bool:
        # TODO: Implement admin role checking
        return False

class UserPreferences(Base):
    __tablename__ = "user_preferences"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    regions = Column(JSON, nullable=True)  # List of region names
    alert_types = Column(JSON, nullable=True)  # List of disaster types
    frequency = Column(String(20), default="instant")  # instant, hourly, daily
    gps_enabled = Column(Boolean, default=True)
    language = Column(String(10), default="en")
    notification_channels = Column(JSON, nullable=True)  # List of channels
    
    # Relationships
    user = relationship("User", back_populates="preferences")

# Pydantic Models (for API requests/responses)
class FrequencyEnum(str, Enum):
    instant = "instant"
    hourly = "hourly"
    daily = "daily"

class LanguageEnum(str, Enum):
    en = "en"
    hi = "hi"
    es = "es"
    fr = "fr"
    ar = "ar"
    zh = "zh"
    pt = "pt"

class NotificationChannelEnum(str, Enum):
    email = "email"
    sms = "sms"
    push = "push"
    telegram = "telegram"

class DisasterTypeEnum(str, Enum):
    flood = "flood"
    heatwave = "heatwave"
    earthquake = "earthquake"
    wildfire = "wildfire"
    cyclone = "cyclone"
    drought = "drought"
    landslide = "landslide"
    other = "other"

class UserBase(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    
    @validator('phone')
    def validate_phone(cls, v):
        if v is not None and len(v.strip()) == 0:
            return None
        return v

class UserCreate(UserBase):
    uid: str  # Firebase UID
    password: Optional[str] = None  # For non-Firebase registration
    
    @validator('uid')
    def validate_uid(cls, v):
        if len(v.strip()) == 0:
            raise ValueError('UID cannot be empty')
        return v

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    
    @validator('phone')
    def validate_phone(cls, v):
        if v is not None and len(v.strip()) == 0:
            return None
        return v

class UserPreferencesBase(BaseModel):
    regions: Optional[List[str]] = []
    alert_types: Optional[List[DisasterTypeEnum]] = []
    frequency: FrequencyEnum = FrequencyEnum.instant
    gps_enabled: bool = True
    language: LanguageEnum = LanguageEnum.en
    notification_channels: Optional[List[NotificationChannelEnum]] = []
    
    @validator('regions')
    def validate_regions(cls, v):
        if v and len(v) > 50:
            raise ValueError('Maximum 50 regions allowed')
        return v
    
    @validator('alert_types')
    def validate_alert_types(cls, v):
        if v and len(v) > 20:
            raise ValueError('Maximum 20 alert types allowed')
        return v

class UserPreferencesCreate(UserPreferencesBase):
    user_id: int

class UserPreferencesUpdate(UserPreferencesBase):
    pass

class UserPreferencesInDB(UserPreferencesBase):
    id: int
    user_id: int
    
    class Config:
        orm_mode = True

class UserInDB(UserBase):
    id: int
    uid: str
    created_at: datetime
    updated_at: datetime
    preferences: Optional[UserPreferencesInDB] = None
    
    class Config:
        orm_mode = True

class UserResponse(BaseModel):
    id: int
    uid: str
    email: str
    phone: Optional[str]
    created_at: datetime
    updated_at: datetime
    preferences: Optional[UserPreferencesInDB] = None
    
    class Config:
        orm_mode = True

class UserStats(BaseModel):
    user_id: int
    reports_submitted: int = 0
    alerts_received: int = 0
    accuracy_score: float = 0.0
    reputation_score: float = 0.0
    days_active: int = 0
    last_login: Optional[datetime] = None

class UserActivity(BaseModel):
    user_id: int
    activity_type: str  # 'login', 'report_submit', 'alert_acknowledge', etc.
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

class UserSession(BaseModel):
    user_id: int
    session_id: str
    device_info: Optional[Dict[str, str]] = None
    ip_address: str
    user_agent: str
    created_at: datetime
    expires_at: datetime
    is_active: bool = True

class EmergencyContact(BaseModel):
    name: str
    phone: str
    relationship: str  # 'family', 'friend', 'colleague', 'emergency_service'
    priority: int = 1  # 1 = highest priority
    
    @validator('phone')
    def validate_emergency_phone(cls, v):
        if len(v.strip()) < 10:
            raise ValueError('Emergency contact phone must be valid')
        return v
    
    @validator('priority')
    def validate_priority(cls, v):
        if not 1 <= v <= 10:
            raise ValueError('Priority must be between 1 and 10')
        return v

class UserProfile(BaseModel):
    user_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[Dict[str, float]] = None  # {lat, lng}
    privacy_settings: Optional[Dict[str, bool]] = None
    emergency_contacts: Optional[List[EmergencyContact]] = []
    
    @validator('bio')
    def validate_bio(cls, v):
        if v and len(v) > 500:
            raise ValueError('Bio cannot exceed 500 characters')
        return v
    
    @validator('emergency_contacts')
    def validate_emergency_contacts(cls, v):
        if v and len(v) > 10:
            raise ValueError('Maximum 10 emergency contacts allowed')
        return v

class UserPublicProfile(BaseModel):
    """Public profile information (for community features)"""
    user_id: int
    display_name: str
    avatar_url: Optional[str] = None
    reputation_score: float
    reports_count: int
    verified_reports: int
    join_date: datetime
    badges: Optional[List[str]] = []

class UserBadge(BaseModel):
    badge_id: str
    name: str
    description: str
    icon_url: str
    earned_at: datetime
    criteria: Dict[str, Any]

class UserNotificationSettings(BaseModel):
    user_id: int
    email_notifications: bool = True
    sms_notifications: bool = False
    push_notifications: bool = True
    telegram_notifications: bool = False
    quiet_hours_start: Optional[str] = None  # "22:00"
    quiet_hours_end: Optional[str] = None    # "07:00"
    emergency_override: bool = True
    frequency_limit: Optional[int] = None    # Max notifications per hour
    location_based: bool = True
    disaster_types: List[DisasterTypeEnum] = []
    minimum_severity: str = "medium"  # low, medium, high, critical

# Utility functions for user management
def create_default_preferences(user_id: int) -> UserPreferencesCreate:
    """Create default preferences for a new user"""
    return UserPreferencesCreate(
        user_id=user_id,
        regions=[],
        alert_types=[
            DisasterTypeEnum.flood,
            DisasterTypeEnum.heatwave,
            DisasterTypeEnum.earthquake,
            DisasterTypeEnum.wildfire
        ],
        frequency=FrequencyEnum.instant,
        gps_enabled=True,
        language=LanguageEnum.en,
        notification_channels=[
            NotificationChannelEnum.email,
            NotificationChannelEnum.push
        ]
    )

def validate_user_permissions(user: User, required_role: str = "user") -> bool:
    """Validate user permissions"""
    # TODO: Implement role-based access control
    if required_role == "admin":
        return user.is_admin
    return True

def calculate_user_reputation(user_stats: UserStats) -> float:
    """Calculate user reputation score based on activity"""
    base_score = 50.0  # Starting reputation
    
    # Positive factors
    reputation = base_score
    reputation += min(user_stats.reports_submitted * 2, 100)  # Max 100 points for reports
    reputation += min(user_stats.accuracy_score * 50, 50)     # Max 50 points for accuracy
    reputation += min(user_stats.days_active * 0.5, 25)      # Max 25 points for activity
    
    # Cap at 100
    return min(reputation, 100.0)