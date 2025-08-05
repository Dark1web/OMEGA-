"""
SentinelX Supabase Authentication Service
Replaces Firebase authentication with Supabase auth
"""

import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from supabase import create_client, Client
import uuid

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ValidationError
from app.core.logging import SecurityLogger

class SupabaseAuthService:
    """Supabase authentication service"""
    
    def __init__(self):
        self.supabase: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_KEY
        )
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    def hash_password(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(password, hashed)
    
    async def create_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new user"""
        try:
            # Hash password
            hashed_password = self.hash_password(user_data['password'])
            
            # Create user in Supabase auth
            auth_response = await self.supabase.auth.sign_up({
                "email": user_data['email'],
                "password": user_data['password'],
                "options": {
                    "data": {
                        "first_name": user_data.get('first_name'),
                        "last_name": user_data.get('last_name'),
                        "phone": user_data.get('phone'),
                        "language": user_data.get('language', 'en'),
                        "gps_enabled": user_data.get('gps_enabled', True)
                    }
                }
            })
            
            if auth_response.user:
                user_id = auth_response.user.id
                
                # Create user profile in our custom table
                profile_data = {
                    "id": user_id,
                    "email": user_data['email'],
                    "phone": user_data.get('phone'),
                    "password_hash": hashed_password,
                    "first_name": user_data.get('first_name'),
                    "last_name": user_data.get('last_name'),
                    "language": user_data.get('language', 'en'),
                    "gps_enabled": user_data.get('gps_enabled', True),
                    "is_verified": False,
                    "is_active": True,
                    "created_at": datetime.utcnow().isoformat()
                }
                
                await self.supabase.table('auth.users').insert(profile_data).execute()
                
                # Create user preferences
                preferences_data = {
                    "user_id": user_id,
                    "regions": user_data.get('regions', []),
                    "alert_types": user_data.get('alert_types', ["flood", "heatwave", "earthquake", "wildfire"]),
                    "frequency": user_data.get('frequency', 'instant'),
                    "notification_channels": user_data.get('notification_channels', {
                        "email": True,
                        "sms": False,
                        "push": True,
                        "telegram": False
                    }),
                    "emergency_contacts": user_data.get('emergency_contacts', [])
                }
                
                await self.supabase.table('user_preferences').insert(preferences_data).execute()
                
                # Create user stats
                stats_data = {
                    "user_id": user_id,
                    "reports_submitted": 0,
                    "alerts_received": 0,
                    "accuracy_score": 0.0,
                    "reputation_score": 0
                }
                
                await self.supabase.table('user_stats').insert(stats_data).execute()
                
                return {
                    "user_id": user_id,
                    "email": user_data['email'],
                    "is_verified": False
                }
            else:
                raise AuthenticationError("Failed to create user")
                
        except Exception as e:
            SecurityLogger.log_error(f"User creation failed: {str(e)}")
            raise AuthenticationError(f"User creation failed: {str(e)}")
    
    async def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        """Authenticate user with email and password"""
        try:
            # Sign in with Supabase auth
            auth_response = await self.supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            if auth_response.user:
                user_id = auth_response.user.id
                
                # Get user profile
                profile_response = await self.supabase.table('auth.users').select('*').eq('id', user_id).execute()
                
                if profile_response.data:
                    user_profile = profile_response.data[0]
                    
                    # Update last login
                    await self.supabase.table('auth.users').update({
                        "last_login": datetime.utcnow().isoformat()
                    }).eq('id', user_id).execute()
                    
                    return {
                        "user_id": user_id,
                        "email": user_profile['email'],
                        "first_name": user_profile.get('first_name'),
                        "last_name": user_profile.get('last_name'),
                        "is_verified": user_profile.get('is_verified', False),
                        "is_active": user_profile.get('is_active', True)
                    }
                else:
                    raise AuthenticationError("User profile not found")
            else:
                raise AuthenticationError("Invalid credentials")
                
        except Exception as e:
            SecurityLogger.log_error(f"Authentication failed: {str(e)}")
            raise AuthenticationError("Invalid credentials")
    
    async def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user profile"""
        try:
            # Get user profile
            profile_response = await self.supabase.table('auth.users').select('*').eq('id', user_id).execute()
            
            if not profile_response.data:
                raise AuthenticationError("User not found")
            
            user_profile = profile_response.data[0]
            
            # Get user preferences
            preferences_response = await self.supabase.table('user_preferences').select('*').eq('user_id', user_id).execute()
            preferences = preferences_response.data[0] if preferences_response.data else {}
            
            # Get user stats
            stats_response = await self.supabase.table('user_stats').select('*').eq('user_id', user_id).execute()
            stats = stats_response.data[0] if stats_response.data else {}
            
            return {
                "user_id": user_id,
                "email": user_profile['email'],
                "phone": user_profile.get('phone'),
                "first_name": user_profile.get('first_name'),
                "last_name": user_profile.get('last_name'),
                "avatar_url": user_profile.get('avatar_url'),
                "language": user_profile.get('language', 'en'),
                "gps_enabled": user_profile.get('gps_enabled', True),
                "is_verified": user_profile.get('is_verified', False),
                "is_active": user_profile.get('is_active', True),
                "created_at": user_profile.get('created_at'),
                "last_login": user_profile.get('last_login'),
                "preferences": preferences,
                "stats": stats
            }
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to get user profile: {str(e)}")
            raise AuthenticationError("Failed to get user profile")
    
    async def update_user_profile(self, user_id: str, profile_data: Dict[str, Any]) -> bool:
        """Update user profile"""
        try:
            # Update user profile
            update_data = {}
            for key in ['first_name', 'last_name', 'phone', 'avatar_url', 'language', 'gps_enabled']:
                if key in profile_data:
                    update_data[key] = profile_data[key]
            
            if update_data:
                update_data['updated_at'] = datetime.utcnow().isoformat()
                
                await self.supabase.table('auth.users').update(update_data).eq('id', user_id).execute()
            
            # Update preferences if provided
            if 'preferences' in profile_data:
                await self.supabase.table('user_preferences').update(profile_data['preferences']).eq('user_id', user_id).execute()
            
            return True
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to update user profile: {str(e)}")
            raise AuthenticationError("Failed to update user profile")
    
    async def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change user password"""
        try:
            # Get current password hash
            profile_response = await self.supabase.table('auth.users').select('password_hash').eq('id', user_id).execute()
            
            if not profile_response.data:
                raise AuthenticationError("User not found")
            
            current_hash = profile_response.data[0]['password_hash']
            
            # Verify current password
            if not self.verify_password(current_password, current_hash):
                raise AuthenticationError("Current password is incorrect")
            
            # Hash new password
            new_hash = self.hash_password(new_password)
            
            # Update password
            await self.supabase.table('auth.users').update({
                "password_hash": new_hash,
                "updated_at": datetime.utcnow().isoformat()
            }).eq('id', user_id).execute()
            
            # Update Supabase auth password
            await self.supabase.auth.update_user({
                "password": new_password
            })
            
            SecurityLogger.log_suspicious_activity(
                user_id=user_id,
                activity="password_changed",
                details={"timestamp": datetime.utcnow().isoformat()}
            )
            
            return True
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to change password: {str(e)}")
            raise AuthenticationError("Failed to change password")
    
    async def delete_user(self, user_id: str) -> bool:
        """Delete user account (soft delete)"""
        try:
            # Soft delete user
            await self.supabase.table('auth.users').update({
                "deleted_at": datetime.utcnow().isoformat(),
                "is_active": False
            }).eq('id', user_id).execute()
            
            SecurityLogger.log_suspicious_activity(
                user_id=user_id,
                activity="account_deleted",
                details={"timestamp": datetime.utcnow().isoformat()}
            )
            
            return True
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to delete user: {str(e)}")
            raise AuthenticationError("Failed to delete user")
    
    async def verify_email(self, user_id: str) -> bool:
        """Verify user email"""
        try:
            await self.supabase.table('auth.users').update({
                "is_verified": True,
                "updated_at": datetime.utcnow().isoformat()
            }).eq('id', user_id).execute()
            
            return True
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to verify email: {str(e)}")
            raise AuthenticationError("Failed to verify email")
    
    async def reset_password(self, email: str) -> bool:
        """Send password reset email"""
        try:
            await self.supabase.auth.reset_password_email(email)
            return True
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to send password reset: {str(e)}")
            raise AuthenticationError("Failed to send password reset email")
    
    async def get_users_in_area(self, location: Dict[str, float], radius_meters: int) -> List[Dict[str, Any]]:
        """Get users in a specific area"""
        try:
            # Query users in the area using PostGIS
            query = f"""
            SELECT u.id, u.email, u.first_name, u.last_name, ul.location, ul.recorded_at
            FROM auth.users u
            JOIN user_locations ul ON u.id = ul.user_id
            WHERE ST_DWithin(
                ul.location::geometry,
                ST_MakePoint({location['lng']}, {location['lat']})::geometry,
                {radius_meters}
            )
            AND ul.recorded_at > NOW() - INTERVAL '1 hour'
            AND u.is_active = true
            AND u.deleted_at IS NULL
            """
            
            response = await self.supabase.rpc('exec_sql', {"sql": query}).execute()
            
            return response.data if response.data else []
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to get users in area: {str(e)}")
            return []
    
    async def create_session_token(self, user_id: str, expires_hours: int = 24) -> str:
        """Create a custom session token"""
        try:
            # Get user profile
            profile_response = await self.supabase.table('auth.users').select('email, first_name, last_name').eq('id', user_id).execute()
            
            if not profile_response.data:
                raise AuthenticationError("User not found")
            
            user_profile = profile_response.data[0]
            
            # Create JWT token
            payload = {
                "sub": user_id,
                "email": user_profile['email'],
                "name": f"{user_profile.get('first_name', '')} {user_profile.get('last_name', '')}".strip(),
                "exp": datetime.utcnow() + timedelta(hours=expires_hours),
                "iat": datetime.utcnow(),
                "type": "access"
            }
            
            token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
            
            return token
            
        except Exception as e:
            SecurityLogger.log_error(f"Failed to create session token: {str(e)}")
            raise AuthenticationError("Failed to create session token")
    
    async def verify_session_token(self, token: str) -> Dict[str, Any]:
        """Verify a session token"""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            
            # Check if user still exists and is active
            profile_response = await self.supabase.table('auth.users').select('id, email, is_active').eq('id', payload['sub']).execute()
            
            if not profile_response.data:
                raise AuthenticationError("User not found")
            
            user_profile = profile_response.data[0]
            
            if not user_profile['is_active']:
                raise AuthenticationError("User account is inactive")
            
            return {
                "user_id": payload['sub'],
                "email": payload['email'],
                "name": payload.get('name', ''),
                "exp": payload['exp']
            }
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid token")
        except Exception as e:
            SecurityLogger.log_error(f"Token verification failed: {str(e)}")
            raise AuthenticationError("Token verification failed")

# Global instance
supabase_auth = SupabaseAuthService() 