"""
SentinelX Security & Authentication
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import firebase_admin
from firebase_admin import auth as firebase_auth
from app.core.config import settings
from app.core.logging import SecurityLogger
import secrets
import hashlib
import re

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Bearer token
security = HTTPBearer()

# Security utilities
class PasswordValidator:
    """Password strength validation"""
    
    @staticmethod
    def validate_password(password: str) -> Dict[str, Any]:
        """Validate password strength"""
        errors = []
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        
        if len(password) > 128:
            errors.append("Password must be less than 128 characters")
        
        if not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")
        
        if not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")
        
        if not re.search(r"\d", password):
            errors.append("Password must contain at least one number")
        
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            errors.append("Password must contain at least one special character")
        
        # Check for common patterns
        common_patterns = [
            r"123", r"abc", r"password", r"admin", r"user",
            r"qwerty", r"letmein", r"welcome"
        ]
        
        for pattern in common_patterns:
            if re.search(pattern, password.lower()):
                errors.append("Password contains common patterns and is not secure")
                break
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "strength": calculate_password_strength(password)
        }

def calculate_password_strength(password: str) -> str:
    """Calculate password strength score"""
    score = 0
    
    # Length bonus
    score += min(len(password) * 2, 20)
    
    # Character variety bonus
    if re.search(r"[a-z]", password):
        score += 5
    if re.search(r"[A-Z]", password):
        score += 5
    if re.search(r"\d", password):
        score += 5
    if re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        score += 10
    
    # Penalty for repeated characters
    if len(set(password)) < len(password) * 0.7:
        score -= 10
    
    if score >= 40:
        return "strong"
    elif score >= 25:
        return "medium"
    else:
        return "weak"

# Password utilities
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Generate password hash"""
    return pwd_context.hash(password)

# JWT token utilities
def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS)
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.JWTError:
        return None

# Firebase Authentication
class FirebaseAuth:
    """Firebase authentication utilities"""
    
    @staticmethod
    async def verify_firebase_token(token: str) -> Optional[Dict[str, Any]]:
        """Verify Firebase ID token"""
        try:
            decoded_token = firebase_auth.verify_id_token(token)
            return decoded_token
        except Exception as e:
            SecurityLogger.log_suspicious_activity(
                user_id="unknown",
                activity="invalid_firebase_token",
                details={"error": str(e)}
            )
            return None
    
    @staticmethod
    async def get_firebase_user(uid: str) -> Optional[Dict[str, Any]]:
        """Get Firebase user by UID"""
        try:
            user = firebase_auth.get_user(uid)
            return {
                "uid": user.uid,
                "email": user.email,
                "email_verified": user.email_verified,
                "phone_number": user.phone_number,
                "display_name": user.display_name,
                "photo_url": user.photo_url,
                "disabled": user.disabled,
                "created_at": user.user_metadata.creation_timestamp,
                "last_sign_in": user.user_metadata.last_sign_in_timestamp
            }
        except Exception:
            return None

# Rate limiting
class RateLimiter:
    """Simple rate limiting implementation"""
    
    def __init__(self):
        self.requests = {}  # In production, use Redis
    
    def is_allowed(self, identifier: str, limit: int, window: int) -> bool:
        """Check if request is allowed based on rate limit"""
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=window)
        
        if identifier not in self.requests:
            self.requests[identifier] = []
        
        # Clean old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if req_time > window_start
        ]
        
        # Check limit
        if len(self.requests[identifier]) >= limit:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True

# Rate limiter instance
rate_limiter = RateLimiter()

# Authentication dependencies
async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Get current authenticated user"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = credentials.credentials
    
    # Try JWT token first
    payload = verify_token(token)
    if payload:
        user_id = payload.get("sub")
        if user_id is None:
            SecurityLogger.log_suspicious_activity(
                user_id="unknown",
                activity="invalid_jwt_token",
                details={"token_payload": payload}
            )
            raise credentials_exception
        
        SecurityLogger.log_auth_attempt(
            user_id=user_id,
            success=True,
            ip=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
        
        return {
            "user_id": user_id,
            "auth_type": "jwt",
            "token_data": payload
        }
    
    # Try Firebase token
    firebase_data = await FirebaseAuth.verify_firebase_token(token)
    if firebase_data:
        user_id = firebase_data.get("uid")
        
        SecurityLogger.log_auth_attempt(
            user_id=user_id,
            success=True,
            ip=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
        
        return {
            "user_id": user_id,
            "auth_type": "firebase",
            "token_data": firebase_data
        }
    
    # Authentication failed
    SecurityLogger.log_auth_attempt(
        user_id="unknown",
        success=False,
        ip=request.client.host,
        user_agent=request.headers.get("user-agent")
    )
    
    raise credentials_exception

async def get_current_active_user(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get current active user (additional validation)"""
    
    # Add additional checks here if needed
    # For example, check if user is disabled in database
    
    return current_user

# Role-based access control
class RequireRole:
    """Dependency for role-based access control"""
    
    def __init__(self, required_roles: List[str]):
        self.required_roles = required_roles
    
    def __call__(self, current_user: Dict[str, Any] = Depends(get_current_user)):
        user_roles = current_user.get("token_data", {}).get("roles", [])
        
        if not any(role in user_roles for role in self.required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        
        return current_user

# Permission system
class Permission:
    """Permission checking utilities"""
    
    PERMISSIONS = {
        "read_alerts": ["user", "admin", "moderator"],
        "create_alerts": ["admin", "moderator", "system"],
        "delete_alerts": ["admin"],
        "read_reports": ["user", "admin", "moderator"],
        "create_reports": ["user", "admin", "moderator"],
        "verify_reports": ["admin", "moderator"],
        "admin_dashboard": ["admin"],
        "moderate_content": ["admin", "moderator"],
        "manage_users": ["admin"],
        "system_operations": ["system", "admin"]
    }
    
    @staticmethod
    def check_permission(user_roles: List[str], permission: str) -> bool:
        """Check if user has specific permission"""
        required_roles = Permission.PERMISSIONS.get(permission, [])
        return any(role in user_roles for role in required_roles)

def require_permission(permission: str):
    """Dependency factory for permission-based access control"""
    
    def permission_checker(current_user: Dict[str, Any] = Depends(get_current_user)):
        user_roles = current_user.get("token_data", {}).get("roles", ["user"])
        
        if not Permission.check_permission(user_roles, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required"
            )
        
        return current_user
    
    return permission_checker

# API Key authentication (for system services)
class APIKeyAuth:
    """API Key authentication for system services"""
    
    def __init__(self):
        self.api_keys = {
            # In production, store these in database/environment variables
            "system": settings.SYSTEM_API_KEY if hasattr(settings, 'SYSTEM_API_KEY') else None,
            "ml_service": settings.ML_API_KEY if hasattr(settings, 'ML_API_KEY') else None
        }
    
    def verify_api_key(self, api_key: str) -> Optional[str]:
        """Verify API key and return service name"""
        for service_name, key in self.api_keys.items():
            if key and secrets.compare_digest(api_key, key):
                return service_name
        return None

api_key_auth = APIKeyAuth()

# Security headers middleware
def add_security_headers(response):
    """Add security headers to response"""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://apis.google.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: https:; "
        "connect-src 'self' wss: https:;"
    )
    return response

# Input validation and sanitization
class InputValidator:
    """Input validation utilities"""
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """Validate phone number format"""
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        # Check if it's between 10-15 digits
        return 10 <= len(digits) <= 15
    
    @staticmethod
    def sanitize_html(text: str) -> str:
        """Basic HTML sanitization"""
        # Remove HTML tags
        clean_text = re.sub(r'<[^>]+>', '', text)
        # Remove JavaScript
        clean_text = re.sub(r'javascript:', '', clean_text, flags=re.IGNORECASE)
        return clean_text.strip()
    
    @staticmethod
    def validate_coordinates(lat: float, lng: float) -> bool:
        """Validate GPS coordinates"""
        return -90 <= lat <= 90 and -180 <= lng <= 180