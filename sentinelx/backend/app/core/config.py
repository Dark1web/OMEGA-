"""
SentinelX Configuration Settings
"""

from pydantic_settings import BaseSettings
from pydantic import validator
from typing import List, Optional
import os
from pathlib import Path

class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "SentinelX"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    API_VERSION: str = "v1"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Security
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "https://sentinelx.app",
        "https://www.sentinelx.app"
    ]
    
    @validator('CORS_ORIGINS', pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    # Database - MySQL
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_DATABASE: str
    
    @property
    def MYSQL_URL(self) -> str:
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
    
    # Database - Supabase
    SUPABASE_URL: str
    SUPABASE_SERVICE_KEY: str
    SUPABASE_ANON_KEY: str
    
    # Firebase
    FIREBASE_PROJECT_ID: str
    FIREBASE_API_KEY: str
    FIREBASE_AUTH_DOMAIN: str
    FIREBASE_DATABASE_URL: str
    FIREBASE_STORAGE_BUCKET: str
    FIREBASE_MESSAGING_SENDER_ID: str
    FIREBASE_APP_ID: str
    FIREBASE_SERVICE_ACCOUNT_PATH: Optional[str] = None
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_PASSWORD: Optional[str] = None
    CACHE_TTL: int = 3600  # seconds
    
    # External APIs
    OPENWEATHERMAP_API_KEY: str = "8c1aa174f208ee5ceb6a8d4b0501ce4e"
    OPENWEATHERMAP_PRO_API_KEY: str = "05e5b0a2e0ba2e1ab0bd622a30ea0a93"
    WEATHERAPI_API_KEY: str = "83f93258b0b842e8a9d185043250408"
    NEWS_API_KEY: str = "77bc81dfd0564f93a3fe8f7f32f6c1fa"
    GNEWS_API_KEY: str = "2764ac6fca05b28399e688c5322b7d9b"
    GOOGLE_MAPS_API_KEY: str
    MAPBOX_ACCESS_TOKEN: str
    
    # Twitter API
    TWITTER_API_KEY: str
    TWITTER_API_SECRET: str
    TWITTER_ACCESS_TOKEN: str
    TWITTER_ACCESS_TOKEN_SECRET: str
    TWITTER_BEARER_TOKEN: str
    
    # Communication Services
    TWILIO_ACCOUNT_SID: str
    TWILIO_AUTH_TOKEN: str
    TWILIO_PHONE_NUMBER: str
    SENDGRID_API_KEY: str
    TELEGRAM_BOT_TOKEN: str
    
    # ML Models
    HUGGINGFACE_API_KEY: Optional[str] = None
    HUGGINGFACE_MODEL_ENDPOINT: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 50  # MB
    SUPPORTED_IMAGE_FORMATS: List[str] = ["jpg", "jpeg", "png", "webp"]
    SUPPORTED_VIDEO_FORMATS: List[str] = ["mp4", "webm", "mov"]
    UPLOAD_DIR: str = "uploads"
    
    @validator('SUPPORTED_IMAGE_FORMATS', 'SUPPORTED_VIDEO_FORMATS', pre=True)
    def split_formats(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    LOG_LEVEL: str = "INFO"
    
    # Performance
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 0
    API_TIMEOUT: int = 30  # seconds
    API_RATE_LIMIT: int = 1000  # requests per hour per IP
    
    # Feature Flags
    ENABLE_VOICE_ASSISTANT: bool = True
    ENABLE_MISINFORMATION_DETECTION: bool = True
    ENABLE_GPS_TRACKING: bool = True
    ENABLE_SOCIAL_MEDIA_MONITORING: bool = True
    ENABLE_EDGE_DEPLOYMENT: bool = False
    
    # Background Tasks
    WEATHER_UPDATE_INTERVAL: int = 600  # 10 minutes
    NEWS_SCRAPE_INTERVAL: int = 300  # 5 minutes
    SOCIAL_MONITOR_INTERVAL: int = 120  # 2 minutes
    ML_PREDICTION_INTERVAL: int = 900  # 15 minutes
    ALERT_PROCESS_INTERVAL: int = 60  # 1 minute
    
    # Geospatial
    DEFAULT_SEARCH_RADIUS: int = 50000  # 50km in meters
    MAX_SEARCH_RADIUS: int = 200000  # 200km in meters
    GPS_ACCURACY_THRESHOLD: float = 100.0  # meters
    
    # Alert System
    ALERT_EXPIRY_HOURS: int = 24
    MAX_ALERTS_PER_USER_PER_DAY: int = 100
    CRITICAL_ALERT_RADIUS: int = 10000  # 10km
    
    # Edge Device Configuration (optional)
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_USERNAME: Optional[str] = None
    MQTT_PASSWORD: Optional[str] = None
    
    # AWS Configuration (for backups/storage)
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    S3_BUCKET_NAME: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Create settings instance
settings = Settings()

# Validate critical settings
def validate_settings():
    """Validate critical configuration settings"""
    required_fields = [
        'JWT_SECRET_KEY',
        'MYSQL_USER',
        'MYSQL_PASSWORD',
        'MYSQL_DATABASE',
        'SUPABASE_URL',
        'SUPABASE_SERVICE_KEY',
        'FIREBASE_PROJECT_ID',
        'OPENWEATHERMAP_API_KEY'
    ]
    
    missing_fields = []
    for field in required_fields:
        if not getattr(settings, field, None):
            missing_fields.append(field)
    
    if missing_fields:
        raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")
    
    # Validate JWT secret strength
    if len(settings.JWT_SECRET_KEY) < 32:
        raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
    
    return True

# Additional configuration helpers
class DatabaseConfig:
    """Database-specific configuration"""
    
    MYSQL_CONFIG = {
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": 30,
        "pool_recycle": 3600,
        "echo": settings.DEBUG
    }
    
    SUPABASE_CONFIG = {
        "url": settings.SUPABASE_URL,
        "key": settings.SUPABASE_SERVICE_KEY,
        "options": {
            "schema": "public",
            "headers": {"apikey": settings.SUPABASE_SERVICE_KEY}
        }
    }

class APIConfig:
    """External API configuration"""
    
    WEATHER_CONFIG = {
        "base_url": "http://api.openweathermap.org/data/2.5",
        "api_key": settings.OPENWEATHERMAP_API_KEY,
        "pro_api_key": settings.OPENWEATHERMAP_PRO_API_KEY,
        "weatherapi_key": settings.WEATHERAPI_API_KEY,
        "units": "metric",
        "timeout": settings.API_TIMEOUT
    }
    
    NEWS_CONFIG = {
        "base_url": "https://newsapi.org/v2",
        "api_key": settings.NEWS_API_KEY,
        "gnews_api_key": settings.GNEWS_API_KEY,
        "page_size": 100,
        "timeout": settings.API_TIMEOUT
    }
    
    TWITTER_CONFIG = {
        "api_key": settings.TWITTER_API_KEY,
        "api_secret": settings.TWITTER_API_SECRET,
        "access_token": settings.TWITTER_ACCESS_TOKEN,
        "access_token_secret": settings.TWITTER_ACCESS_TOKEN_SECRET,
        "bearer_token": settings.TWITTER_BEARER_TOKEN,
        "timeout": settings.API_TIMEOUT
    }

# Environment-specific configurations
def get_environment_config():
    """Get environment-specific configuration"""
    if settings.ENVIRONMENT == "production":
        return {
            "debug": False,
            "log_level": "WARNING",
            "cors_origins": ["https://sentinelx.app", "https://www.sentinelx.app"]
        }
    elif settings.ENVIRONMENT == "staging":
        return {
            "debug": False,
            "log_level": "INFO",
            "cors_origins": ["https://staging.sentinelx.app"]
        }
    else:  # development
        return {
            "debug": True,
            "log_level": "DEBUG",
            "cors_origins": ["http://localhost:3000", "http://localhost:3001"]
        }

# Validate settings on import
validate_settings()