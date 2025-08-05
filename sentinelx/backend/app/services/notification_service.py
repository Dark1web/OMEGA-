"""
SentinelX Notification Service
Handles multi-channel notifications (SMS, Email, Push, Telegram)
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

# External services
import httpx
from twilio.rest import Client as TwilioClient
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import settings
from app.core.database import get_mysql_session, get_supabase_client
from app.core.exceptions import SMSError, EmailError, NotificationSendError
from app.core.logging import APILogger
from app.services.location_service import LocationService

class NotificationService:
    """Multi-channel notification service"""
    
    def __init__(self):
        # Initialize service clients
        self.twilio_client = TwilioClient(
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_AUTH_TOKEN
        ) if hasattr(settings, 'TWILIO_ACCOUNT_SID') else None
        
        self.sendgrid_client = SendGridAPIClient(
            api_key=settings.SENDGRID_API_KEY
        ) if hasattr(settings, 'SENDGRID_API_KEY') else None
        
        self.telegram_bot_token = getattr(settings, 'TELEGRAM_BOT_TOKEN', None)
        
        self.location_service = LocationService()
    
    async def dispatch_alert_notifications(
        self, 
        alert_id: str, 
        alert_data: Dict[str, Any], 
        affected_users: List[Dict[str, Any]]
    ):
        """Dispatch notifications for a new alert to affected users"""
        try:
            # Get users in affected area
            users_in_area = await self.location_service.get_users_in_radius(
                alert_data["location_lat"],
                alert_data["location_lng"],
                alert_data["affected_radius"]
            )
            
            # Get user preferences and send notifications
            notification_tasks = []
            
            for user in users_in_area:
                user_id = user["user_id"]
                
                # Get user notification preferences
                preferences = await self.get_user_notification_preferences(user_id)
                
                # Create notification tasks based on preferences
                if preferences.get("sms", False):
                    notification_tasks.append(
                        self.send_sms_alert(user_id, alert_data)
                    )
                
                if preferences.get("email", True):  # Default to true
                    notification_tasks.append(
                        self.send_email_alert(user_id, alert_data)
                    )
                
                if preferences.get("push", True):
                    notification_tasks.append(
                        self.send_push_notification(user_id, alert_data)
                    )
                
                if preferences.get("telegram", False):
                    notification_tasks.append(
                        self.send_telegram_alert(user_id, alert_data)
                    )
                
                # Log notification attempt
                await self.log_notification_attempt(user_id, alert_id, "alert_dispatch")
            
            # Execute all notification tasks concurrently
            if notification_tasks:
                results = await asyncio.gather(*notification_tasks, return_exceptions=True)
                
                # Log results
                successful = sum(1 for result in results if not isinstance(result, Exception))
                APILogger.log_error(
                    None, 
                    f"Alert notifications: {successful}/{len(results)} successful"
                )
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.dispatch_alert_notifications")
    
    async def send_sms_alert(self, user_id: int, alert_data: Dict[str, Any]) -> bool:
        """Send SMS alert to user"""
        try:
            if not self.twilio_client:
                return False
            
            # Get user phone number
            user_info = await self.get_user_contact_info(user_id)
            phone = user_info.get("phone")
            
            if not phone:
                return False
            
            # Format SMS message
            message = self.format_sms_message(alert_data)
            
            # Send SMS
            message_obj = self.twilio_client.messages.create(
                body=message,
                from_=settings.TWILIO_PHONE_NUMBER,
                to=phone
            )
            
            # Log successful SMS
            await self.log_notification_sent(
                user_id, 
                alert_data.get("id"), 
                "sms", 
                "sent",
                message_obj.sid
            )
            
            return True
            
        except Exception as e:
            await self.log_notification_sent(
                user_id, 
                alert_data.get("id"), 
                "sms", 
                "failed",
                error_message=str(e)
            )
            raise SMSError(user_info.get("phone", "unknown"), str(e))
    
    async def send_email_alert(self, user_id: int, alert_data: Dict[str, Any]) -> bool:
        """Send email alert to user"""
        try:
            if not self.sendgrid_client:
                return False
            
            # Get user email
            user_info = await self.get_user_contact_info(user_id)
            email = user_info.get("email")
            
            if not email:
                return False
            
            # Format email
            subject, html_content = self.format_email_message(alert_data, user_info)
            
            # Create email
            message = Mail(
                from_email="alerts@sentinelx.app",
                to_emails=email,
                subject=subject,
                html_content=html_content
            )
            
            # Send email
            response = self.sendgrid_client.send(message)
            
            # Log successful email
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "email",
                "sent" if response.status_code == 202 else "failed"
            )
            
            return response.status_code == 202
            
        except Exception as e:
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "email",
                "failed",
                error_message=str(e)
            )
            raise EmailError(user_info.get("email", "unknown"), str(e))
    
    async def send_push_notification(self, user_id: int, alert_data: Dict[str, Any]) -> bool:
        """Send push notification to user's devices"""
        try:
            # This would integrate with Firebase Cloud Messaging (FCM)
            # For now, return True to indicate attempt was made
            
            # Get user's device tokens (would be stored in database)
            device_tokens = await self.get_user_device_tokens(user_id)
            
            if not device_tokens:
                return False
            
            # Format push notification
            notification_data = {
                "title": f"🚨 {alert_data['severity'].title()} {alert_data['type'].title()} Alert",
                "body": alert_data['message'][:100] + "..." if len(alert_data['message']) > 100 else alert_data['message'],
                "data": {
                    "alert_id": alert_data.get("id"),
                    "type": alert_data['type'],
                    "severity": alert_data['severity'],
                    "location": f"{alert_data['location_lat']},{alert_data['location_lng']}"
                }
            }
            
            # Send to FCM (implementation would go here)
            # For now, log the attempt
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "push",
                "sent"
            )
            
            return True
            
        except Exception as e:
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "push",
                "failed",
                error_message=str(e)
            )
            return False
    
    async def send_telegram_alert(self, user_id: int, alert_data: Dict[str, Any]) -> bool:
        """Send Telegram alert to user"""
        try:
            if not self.telegram_bot_token:
                return False
            
            # Get user's Telegram chat ID
            telegram_chat_id = await self.get_user_telegram_chat_id(user_id)
            
            if not telegram_chat_id:
                return False
            
            # Format Telegram message
            message = self.format_telegram_message(alert_data)
            
            # Send via Telegram Bot API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage",
                    json={
                        "chat_id": telegram_chat_id,
                        "text": message,
                        "parse_mode": "HTML"
                    }
                )
            
            success = response.status_code == 200
            
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "telegram",
                "sent" if success else "failed"
            )
            
            return success
            
        except Exception as e:
            await self.log_notification_sent(
                user_id,
                alert_data.get("id"),
                "telegram",
                "failed",
                error_message=str(e)
            )
            return False
    
    async def send_welcome_email(self, email: str, name: str):
        """Send welcome email to new user"""
        try:
            if not self.sendgrid_client:
                return
            
            html_content = f"""
            <html>
            <body>
                <h2>Welcome to SentinelX! 🌟</h2>
                <p>Hi {name},</p>
                <p>Thank you for joining SentinelX, your comprehensive disaster monitoring and alert platform.</p>
                
                <h3>What you can do with SentinelX:</h3>
                <ul>
                    <li>🚨 Receive real-time disaster alerts for your area</li>
                    <li>🗺️ Monitor weather conditions and risk assessments</li>
                    <li>📱 Report community observations and incidents</li>
                    <li>📰 Stay updated with verified news and information</li>
                    <li>🤖 Get AI-powered insights and recommendations</li>
                </ul>
                
                <p>To get started:</p>
                <ol>
                    <li>Set your location preferences in the app</li>
                    <li>Choose which types of alerts you want to receive</li>
                    <li>Enable GPS tracking for location-based alerts</li>
                </ol>
                
                <p>Stay safe and informed!</p>
                <p>The SentinelX Team</p>
                
                <hr>
                <small>
                    If you have any questions, reply to this email or visit our help center.
                </small>
            </body>
            </html>
            """
            
            message = Mail(
                from_email="welcome@sentinelx.app",
                to_emails=email,
                subject="Welcome to SentinelX - Your Disaster Monitoring Platform",
                html_content=html_content
            )
            
            self.sendgrid_client.send(message)
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.send_welcome_email")
    
    async def send_account_deletion_confirmation(self, email: str, user_id: str):
        """Send account deletion confirmation email"""
        try:
            if not self.sendgrid_client:
                return
            
            html_content = f"""
            <html>
            <body>
                <h2>Account Deletion Confirmation</h2>
                <p>Your SentinelX account has been successfully deleted.</p>
                <p>Account ID: {user_id}</p>
                <p>Deletion Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
                
                <p>All your personal data has been removed from our systems.</p>
                <p>If you deleted your account by mistake, please contact support within 30 days.</p>
                
                <p>Thank you for using SentinelX.</p>
            </body>
            </html>
            """
            
            message = Mail(
                from_email="support@sentinelx.app",
                to_emails=email,
                subject="SentinelX Account Deletion Confirmation",
                html_content=html_content
            )
            
            self.sendgrid_client.send(message)
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.send_account_deletion_confirmation")
    
    async def send_alert_resolution_notification(self, alert_id: str):
        """Send notification when alert is resolved"""
        try:
            # Get users who were notified about this alert
            supabase = get_supabase_client()
            
            result = await supabase.table('notifications_sent').select('user_id').eq('alert_id', alert_id).execute()
            
            user_ids = [row['user_id'] for row in result.data]
            
            # Send resolution notifications
            for user_id in user_ids:
                await self.send_push_notification(user_id, {
                    "id": alert_id,
                    "type": "resolution",
                    "severity": "info",
                    "message": "Alert has been resolved and is no longer active",
                    "location_lat": 0,
                    "location_lng": 0
                })
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.send_alert_resolution_notification")
    
    # Helper methods
    async def get_user_contact_info(self, user_id: int) -> Dict[str, Any]:
        """Get user contact information"""
        try:
            async with get_mysql_session() as session:
                result = await session.execute(
                    "SELECT email, phone, first_name, last_name FROM users WHERE id = %s",
                    (user_id,)
                )
                
                row = result.fetchone()
                if row:
                    return {
                        "email": row[0],
                        "phone": row[1],
                        "first_name": row[2],
                        "last_name": row[3]
                    }
                
                return {}
                
        except Exception as e:
            APILogger.log_error(e, "NotificationService.get_user_contact_info")
            return {}
    
    async def get_user_notification_preferences(self, user_id: int) -> Dict[str, bool]:
        """Get user notification channel preferences"""
        try:
            async with get_mysql_session() as session:
                result = await session.execute(
                    "SELECT notification_channels FROM user_preferences WHERE user_id = %s",
                    (user_id,)
                )
                
                row = result.fetchone()
                if row and row[0]:
                    return json.loads(row[0])
                
                # Default preferences
                return {
                    "email": True,
                    "sms": False,
                    "push": True,
                    "telegram": False
                }
                
        except Exception as e:
            APILogger.log_error(e, "NotificationService.get_user_notification_preferences")
            return {"email": True, "push": True}
    
    async def get_user_device_tokens(self, user_id: int) -> List[str]:
        """Get user's FCM device tokens"""
        try:
            # This would query a device_tokens table
            # For now, return empty list
            return []
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.get_user_device_tokens")
            return []
    
    async def get_user_telegram_chat_id(self, user_id: int) -> Optional[str]:
        """Get user's Telegram chat ID"""
        try:
            # This would query user's Telegram integration
            # For now, return None
            return None
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.get_user_telegram_chat_id")
            return None
    
    async def log_notification_attempt(self, user_id: int, alert_id: str, event_type: str):
        """Log notification attempt"""
        try:
            supabase = get_supabase_client()
            
            await supabase.table('notifications_sent').insert({
                "user_id": user_id,
                "alert_id": alert_id,
                "channel": "system",
                "status": "attempted",
                "sent_at": datetime.utcnow().isoformat()
            }).execute()
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.log_notification_attempt")
    
    async def log_notification_sent(
        self, 
        user_id: int, 
        alert_id: Optional[str], 
        channel: str, 
        status: str,
        external_id: Optional[str] = None,
        error_message: Optional[str] = None
    ):
        """Log notification send result"""
        try:
            supabase = get_supabase_client()
            
            log_data = {
                "user_id": user_id,
                "channel": channel,
                "status": status,
                "sent_at": datetime.utcnow().isoformat()
            }
            
            if alert_id:
                log_data["alert_id"] = alert_id
            
            if external_id:
                log_data["external_id"] = external_id
            
            if error_message:
                log_data["error_message"] = error_message
            
            if status == "sent":
                log_data["delivered_at"] = datetime.utcnow().isoformat()
            
            await supabase.table('notifications_sent').insert(log_data).execute()
            
        except Exception as e:
            APILogger.log_error(e, "NotificationService.log_notification_sent")
    
    # Message formatting methods
    def format_sms_message(self, alert_data: Dict[str, Any]) -> str:
        """Format SMS alert message"""
        severity_emoji = {
            "low": "🟡",
            "medium": "🟠", 
            "high": "🔴",
            "critical": "🚨"
        }
        
        emoji = severity_emoji.get(alert_data["severity"], "⚠️")
        
        return (
            f"{emoji} {alert_data['severity'].upper()} {alert_data['type'].upper()} ALERT\n\n"
            f"{alert_data['message']}\n\n"
            f"Location: {alert_data.get('location_mentioned', 'Your area')}\n"
            f"Time: {datetime.utcnow().strftime('%H:%M %d/%m')}\n\n"
            f"Open SentinelX app for details and safety information."
        )
    
    def format_email_message(self, alert_data: Dict[str, Any], user_info: Dict[str, Any]) -> tuple:
        """Format email alert message"""
        severity_color = {
            "low": "#FFC107",
            "medium": "#FF9800",
            "high": "#F44336",
            "critical": "#D32F2F"
        }
        
        color = severity_color.get(alert_data["severity"], "#757575")
        
        subject = f"🚨 {alert_data['severity'].title()} {alert_data['type'].title()} Alert - {alert_data.get('location_mentioned', 'Your Area')}"
        
        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <div style="background: {color}; color: white; padding: 20px;">
                    <h1 style="margin: 0; font-size: 24px;">🚨 {alert_data['severity'].title()} Alert</h1>
                    <p style="margin: 5px 0 0 0; font-size: 16px;">{alert_data['type'].title()} Alert</p>
                </div>
                
                <div style="padding: 20px;">
                    <h2 style="color: #333; margin-top: 0;">Alert Details</h2>
                    
                    <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 15px 0;">
                        <p style="margin: 0; font-size: 16px; line-height: 1.5;">{alert_data['message']}</p>
                    </div>
                    
                    <table style="width: 100%; border-collapse: collapse; margin: 15px 0;">
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Location:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee;">{alert_data.get('location_mentioned', 'Your area')}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Severity:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee; color: {color}; font-weight: bold;">{alert_data['severity'].title()}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee;"><strong>Time:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #eee;">{datetime.utcnow().strftime('%H:%M %d %B %Y')} UTC</td>
                        </tr>
                    </table>
                    
                    <div style="background: #e3f2fd; padding: 15px; border-radius: 5px; margin: 20px 0;">
                        <h3 style="margin: 0 0 10px 0; color: #1976d2;">📱 Take Action</h3>
                        <p style="margin: 0;">Open the SentinelX app for detailed safety information, live updates, and emergency resources.</p>
                    </div>
                    
                    <div style="text-align: center; margin: 20px 0;">
                        <a href="https://sentinelx.app" style="background: #2196F3; color: white; text-decoration: none; padding: 12px 24px; border-radius: 5px; display: inline-block;">Open SentinelX App</a>
                    </div>
                </div>
                
                <div style="background: #f5f5f5; padding: 15px; text-align: center; font-size: 12px; color: #666;">
                    <p style="margin: 0;">This alert was sent to {user_info.get('email', '')} because you're subscribed to SentinelX alerts.</p>
                    <p style="margin: 5px 0 0 0;">To update your alert preferences, visit your account settings.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return subject, html_content
    
    def format_telegram_message(self, alert_data: Dict[str, Any]) -> str:
        """Format Telegram alert message"""
        severity_emoji = {
            "low": "🟡",
            "medium": "🟠",
            "high": "🔴", 
            "critical": "🚨"
        }
        
        emoji = severity_emoji.get(alert_data["severity"], "⚠️")
        
        return f"""
{emoji} <b>{alert_data['severity'].upper()} {alert_data['type'].upper()} ALERT</b>

{alert_data['message']}

<b>📍 Location:</b> {alert_data.get('location_mentioned', 'Your area')}
<b>⏰ Time:</b> {datetime.utcnow().strftime('%H:%M %d/%m/%Y')} UTC

<a href="https://sentinelx.app">Open SentinelX App</a> for more details and safety information.
        """