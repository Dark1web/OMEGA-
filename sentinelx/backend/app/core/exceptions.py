"""
SentinelX Custom Exceptions
"""

from typing import Any, Dict, Optional

class CustomException(Exception):
    """Base custom exception"""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

# Authentication & Authorization Exceptions
class AuthenticationError(CustomException):
    """Authentication failed"""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            status_code=401,
            error_code="AUTHENTICATION_FAILED"
        )

class AuthorizationError(CustomException):
    """Authorization failed"""
    
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            message=message,
            status_code=403,
            error_code="AUTHORIZATION_FAILED"
        )

class InvalidTokenError(CustomException):
    """Invalid or expired token"""
    
    def __init__(self, message: str = "Invalid or expired token"):
        super().__init__(
            message=message,
            status_code=401,
            error_code="INVALID_TOKEN"
        )

# Database Exceptions
class DatabaseConnectionError(CustomException):
    """Database connection failed"""
    
    def __init__(self, message: str = "Database connection failed"):
        super().__init__(
            message=message,
            status_code=503,
            error_code="DATABASE_CONNECTION_ERROR"
        )

class RecordNotFoundError(CustomException):
    """Record not found in database"""
    
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} with identifier '{identifier}' not found",
            status_code=404,
            error_code="RECORD_NOT_FOUND",
            details={"resource": resource, "identifier": identifier}
        )

class DuplicateRecordError(CustomException):
    """Duplicate record in database"""
    
    def __init__(self, resource: str, field: str, value: str):
        super().__init__(
            message=f"{resource} with {field} '{value}' already exists",
            status_code=409,
            error_code="DUPLICATE_RECORD",
            details={"resource": resource, "field": field, "value": value}
        )

# Validation Exceptions
class ValidationError(CustomException):
    """Input validation failed"""
    
    def __init__(self, message: str, field: str = None, value: Any = None):
        super().__init__(
            message=message,
            status_code=422,
            error_code="VALIDATION_ERROR",
            details={"field": field, "value": value}
        )

class InvalidCoordinatesError(CustomException):
    """Invalid GPS coordinates"""
    
    def __init__(self, lat: float = None, lng: float = None):
        super().__init__(
            message="Invalid GPS coordinates",
            status_code=422,
            error_code="INVALID_COORDINATES",
            details={"latitude": lat, "longitude": lng}
        )

class InvalidFileFormatError(CustomException):
    """Invalid file format"""
    
    def __init__(self, filename: str, allowed_formats: list):
        super().__init__(
            message=f"Invalid file format for '{filename}'. Allowed formats: {', '.join(allowed_formats)}",
            status_code=422,
            error_code="INVALID_FILE_FORMAT",
            details={"filename": filename, "allowed_formats": allowed_formats}
        )

class FileSizeExceededError(CustomException):
    """File size exceeded limit"""
    
    def __init__(self, filename: str, size_mb: float, max_size_mb: int):
        super().__init__(
            message=f"File '{filename}' size ({size_mb:.1f}MB) exceeds maximum allowed size ({max_size_mb}MB)",
            status_code=413,
            error_code="FILE_SIZE_EXCEEDED",
            details={"filename": filename, "size_mb": size_mb, "max_size_mb": max_size_mb}
        )

# Rate Limiting Exceptions
class RateLimitExceededError(CustomException):
    """Rate limit exceeded"""
    
    def __init__(self, limit: int, window: int, retry_after: int = None):
        super().__init__(
            message=f"Rate limit exceeded: {limit} requests per {window} seconds",
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            details={"limit": limit, "window": window, "retry_after": retry_after}
        )

# External API Exceptions
class ExternalAPIError(CustomException):
    """External API call failed"""
    
    def __init__(self, service: str, message: str = None):
        super().__init__(
            message=message or f"{service} API call failed",
            status_code=502,
            error_code="EXTERNAL_API_ERROR",
            details={"service": service}
        )

class WeatherAPIError(ExternalAPIError):
    """Weather API error"""
    
    def __init__(self, message: str = "Weather data unavailable"):
        super().__init__(service="Weather API", message=message)

class NewsAPIError(ExternalAPIError):
    """News API error"""
    
    def __init__(self, message: str = "News data unavailable"):
        super().__init__(service="News API", message=message)

class SocialMediaAPIError(ExternalAPIError):
    """Social media API error"""
    
    def __init__(self, platform: str, message: str = None):
        super().__init__(
            service=f"{platform} API",
            message=message or f"{platform} data unavailable"
        )

# ML Model Exceptions
class ModelLoadError(CustomException):
    """ML model loading failed"""
    
    def __init__(self, model_name: str):
        super().__init__(
            message=f"Failed to load ML model: {model_name}",
            status_code=503,
            error_code="MODEL_LOAD_ERROR",
            details={"model_name": model_name}
        )

class PredictionError(CustomException):
    """ML prediction failed"""
    
    def __init__(self, model_name: str, error_details: str = None):
        super().__init__(
            message=f"Prediction failed for model: {model_name}",
            status_code=500,
            error_code="PREDICTION_ERROR",
            details={"model_name": model_name, "error_details": error_details}
        )

class InsufficientDataError(CustomException):
    """Insufficient data for processing"""
    
    def __init__(self, operation: str, required_data: str):
        super().__init__(
            message=f"Insufficient data for {operation}: {required_data}",
            status_code=422,
            error_code="INSUFFICIENT_DATA",
            details={"operation": operation, "required_data": required_data}
        )

# Location & GPS Exceptions
class LocationNotFoundError(CustomException):
    """Location not found"""
    
    def __init__(self, query: str):
        super().__init__(
            message=f"Location not found: {query}",
            status_code=404,
            error_code="LOCATION_NOT_FOUND",
            details={"query": query}
        )

class GPSUnavailableError(CustomException):
    """GPS data unavailable"""
    
    def __init__(self, user_id: str):
        super().__init__(
            message="GPS location data unavailable",
            status_code=404,
            error_code="GPS_UNAVAILABLE",
            details={"user_id": user_id}
        )

# Alert System Exceptions
class AlertCreationError(CustomException):
    """Alert creation failed"""
    
    def __init__(self, reason: str):
        super().__init__(
            message=f"Failed to create alert: {reason}",
            status_code=500,
            error_code="ALERT_CREATION_ERROR",
            details={"reason": reason}
        )

class AlertNotFoundError(CustomException):
    """Alert not found"""
    
    def __init__(self, alert_id: str):
        super().__init__(
            message=f"Alert not found: {alert_id}",
            status_code=404,
            error_code="ALERT_NOT_FOUND",
            details={"alert_id": alert_id}
        )

class AlertExpiredError(CustomException):
    """Alert has expired"""
    
    def __init__(self, alert_id: str):
        super().__init__(
            message=f"Alert has expired: {alert_id}",
            status_code=410,
            error_code="ALERT_EXPIRED",
            details={"alert_id": alert_id}
        )

# Report System Exceptions
class ReportSubmissionError(CustomException):
    """Report submission failed"""
    
    def __init__(self, reason: str):
        super().__init__(
            message=f"Failed to submit report: {reason}",
            status_code=500,
            error_code="REPORT_SUBMISSION_ERROR",
            details={"reason": reason}
        )

class ReportNotFoundError(CustomException):
    """Report not found"""
    
    def __init__(self, report_id: str):
        super().__init__(
            message=f"Report not found: {report_id}",
            status_code=404,
            error_code="REPORT_NOT_FOUND",
            details={"report_id": report_id}
        )

class ReportAlreadyVerifiedError(CustomException):
    """Report already verified"""
    
    def __init__(self, report_id: str):
        super().__init__(
            message=f"Report already verified: {report_id}",
            status_code=409,
            error_code="REPORT_ALREADY_VERIFIED",
            details={"report_id": report_id}
        )

# Communication Exceptions
class NotificationSendError(CustomException):
    """Notification sending failed"""
    
    def __init__(self, channel: str, recipient: str, reason: str = None):
        super().__init__(
            message=f"Failed to send {channel} notification to {recipient}",
            status_code=500,
            error_code="NOTIFICATION_SEND_ERROR",
            details={"channel": channel, "recipient": recipient, "reason": reason}
        )

class SMSError(NotificationSendError):
    """SMS sending failed"""
    
    def __init__(self, phone: str, reason: str = None):
        super().__init__(
            channel="SMS",
            recipient=phone,
            reason=reason
        )

class EmailError(NotificationSendError):
    """Email sending failed"""
    
    def __init__(self, email: str, reason: str = None):
        super().__init__(
            channel="Email",
            recipient=email,
            reason=reason
        )

# System Exceptions
class ServiceUnavailableError(CustomException):
    """Service temporarily unavailable"""
    
    def __init__(self, service: str, reason: str = None):
        super().__init__(
            message=f"{service} service is temporarily unavailable",
            status_code=503,
            error_code="SERVICE_UNAVAILABLE",
            details={"service": service, "reason": reason}
        )

class ConfigurationError(CustomException):
    """Configuration error"""
    
    def __init__(self, parameter: str, issue: str):
        super().__init__(
            message=f"Configuration error - {parameter}: {issue}",
            status_code=500,
            error_code="CONFIGURATION_ERROR",
            details={"parameter": parameter, "issue": issue}
        )

class MaintenanceModeError(CustomException):
    """System in maintenance mode"""
    
    def __init__(self, estimated_duration: str = None):
        super().__init__(
            message="System is currently under maintenance",
            status_code=503,
            error_code="MAINTENANCE_MODE",
            details={"estimated_duration": estimated_duration}
        )