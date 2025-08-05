"""
SentinelX Logging Configuration
"""

import logging
import sys
from pathlib import Path
from loguru import logger
from app.core.config import settings
import json
from datetime import datetime

class InterceptHandler(logging.Handler):
    """Intercept standard logging and redirect to loguru"""
    
    def emit(self, record):
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where log originated
        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )

def setup_logging():
    """Configure application logging"""
    
    # Remove default loguru handler
    logger.remove()
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Console handler with colors
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>",
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # File handler for general logs
    logger.add(
        log_dir / "sentinelx.log",
        rotation="1 day",
        retention="30 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        compression="zip"
    )
    
    # File handler for errors
    logger.add(
        log_dir / "errors.log",
        rotation="1 week",
        retention="12 weeks",
        level="ERROR",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message} | {extra}",
        backtrace=True,
        diagnose=True,
        compression="zip"
    )
    
    # JSON log handler for structured logging (production)
    if settings.ENVIRONMENT == "production":
        logger.add(
            log_dir / "sentinelx.json",
            rotation="1 day",
            retention="90 days",
            level="INFO",
            format=lambda record: json.dumps({
                "timestamp": record["time"].isoformat(),
                "level": record["level"].name,
                "module": record["name"],
                "function": record["function"],
                "line": record["line"],
                "message": record["message"],
                "extra": record["extra"]
            }) + "\n",
            compression="gz"
        )
    
    # Intercept standard logging
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    
    # Configure specific loggers
    loggers_to_intercept = [
        "fastapi",
        "uvicorn",
        "uvicorn.access",
        "sqlalchemy.engine",
        "httpx",
        "redis",
        "supabase"
    ]
    
    for logger_name in loggers_to_intercept:
        logging.getLogger(logger_name).handlers = [InterceptHandler()]
    
    # Set log levels for external libraries
    if settings.ENVIRONMENT == "production":
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
    
    return logger

# Custom log formatters for specific use cases
class SecurityLogger:
    """Security-specific logging"""
    
    @staticmethod
    def log_auth_attempt(user_id: str, success: bool, ip: str, user_agent: str = None):
        """Log authentication attempts"""
        logger.info(
            "Authentication attempt",
            extra={
                "event_type": "auth_attempt",
                "user_id": user_id,
                "success": success,
                "ip_address": ip,
                "user_agent": user_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_rate_limit(ip: str, endpoint: str, limit_type: str):
        """Log rate limiting events"""
        logger.warning(
            f"Rate limit exceeded: {limit_type}",
            extra={
                "event_type": "rate_limit",
                "ip_address": ip,
                "endpoint": endpoint,
                "limit_type": limit_type,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_suspicious_activity(user_id: str, activity: str, details: dict):
        """Log suspicious activities"""
        logger.warning(
            f"Suspicious activity: {activity}",
            extra={
                "event_type": "suspicious_activity",
                "user_id": user_id,
                "activity": activity,
                "details": details,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

class APILogger:
    """API-specific logging"""
    
    @staticmethod
    def log_request(method: str, path: str, status_code: int, response_time: float, user_id: str = None):
        """Log API requests"""
        logger.info(
            f"{method} {path} - {status_code} - {response_time:.3f}s",
            extra={
                "event_type": "api_request",
                "method": method,
                "path": path,
                "status_code": status_code,
                "response_time": response_time,
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_error(error: Exception, endpoint: str, user_id: str = None):
        """Log API errors"""
        logger.error(
            f"API Error in {endpoint}: {str(error)}",
            extra={
                "event_type": "api_error",
                "endpoint": endpoint,
                "error_type": type(error).__name__,
                "error_message": str(error),
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

class DisasterLogger:
    """Disaster monitoring specific logging"""
    
    @staticmethod
    def log_alert_created(alert_id: str, alert_type: str, severity: str, location: dict):
        """Log alert creation"""
        logger.info(
            f"Alert created: {alert_type} - {severity}",
            extra={
                "event_type": "alert_created",
                "alert_id": alert_id,
                "alert_type": alert_type,
                "severity": severity,
                "location": location,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_prediction_made(model_name: str, prediction: dict, confidence: float):
        """Log ML predictions"""
        logger.info(
            f"Prediction made by {model_name}",
            extra={
                "event_type": "ml_prediction",
                "model_name": model_name,
                "prediction": prediction,
                "confidence": confidence,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_report_submitted(report_id: str, user_id: str, report_type: str, location: dict):
        """Log community report submissions"""
        logger.info(
            f"Community report submitted: {report_type}",
            extra={
                "event_type": "report_submitted",
                "report_id": report_id,
                "user_id": user_id,
                "report_type": report_type,
                "location": location,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

# Performance monitoring
class PerformanceLogger:
    """Performance monitoring and logging"""
    
    @staticmethod
    def log_slow_query(query: str, execution_time: float, threshold: float = 1.0):
        """Log slow database queries"""
        if execution_time > threshold:
            logger.warning(
                f"Slow query detected: {execution_time:.3f}s",
                extra={
                    "event_type": "slow_query",
                    "query": query[:500],  # Truncate long queries
                    "execution_time": execution_time,
                    "threshold": threshold,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
    
    @staticmethod
    def log_memory_usage(usage_mb: float, threshold_mb: float = 500):
        """Log high memory usage"""
        if usage_mb > threshold_mb:
            logger.warning(
                f"High memory usage: {usage_mb:.1f}MB",
                extra={
                    "event_type": "high_memory_usage",
                    "usage_mb": usage_mb,
                    "threshold_mb": threshold_mb,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )

# Log aggregation for monitoring dashboards
class MetricsLogger:
    """Metrics and KPI logging for dashboards"""
    
    @staticmethod
    def log_user_activity(event: str, user_id: str, metadata: dict = None):
        """Log user activity for analytics"""
        logger.info(
            f"User activity: {event}",
            extra={
                "event_type": "user_activity",
                "event": event,
                "user_id": user_id,
                "metadata": metadata or {},
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @staticmethod
    def log_system_metric(metric_name: str, value: float, unit: str = None):
        """Log system metrics"""
        logger.info(
            f"System metric: {metric_name} = {value}{unit or ''}",
            extra={
                "event_type": "system_metric",
                "metric_name": metric_name,
                "value": value,
                "unit": unit,
                "timestamp": datetime.utcnow().isoformat()
            }
        )