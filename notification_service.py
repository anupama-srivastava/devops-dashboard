"""
Enhanced Notification Service for DevOps Dashboard
Provides web push notifications, email notifications, and real-time alerts
"""

import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import redis
import uuid
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self, redis_client=None, email_config=None):
        self.redis_client = redis_client
        self.email_config = email_config or {}
        self.notification_queue = "notifications:queue"
        self.user_preferences_key = "notifications:preferences"
        
    def send_web_push(self, user_id: str, title: str, message: str, 
                     url: str = None, icon: str = None) -> bool:
        """Send web push notification to user"""
        try:
            notification = {
                'id': str(uuid.uuid4()),
                'user_id': user_id,
                'title': title,
                'message': message,
                'url': url,
                'icon': icon,
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'web_push'
            }
            
            # Store notification
            if self.redis_client:
                self.redis_client.lpush(
                    f"notifications:{user_id}",
                    json.dumps(notification)
                )
                self.redis_client.ltrim(f"notifications:{user_id}", 0, 99)
            
            logger.info(f"Web push notification sent to user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send web push notification: {e}")
            return False
    
    def send_email_notification(self, to_email: str, subject: str, 
                              html_content: str, text_content: str = None) -> bool:
        """Send email notification"""
        if not self.email_config:
            logger.warning("Email configuration not provided")
            return False
            
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_config.get('from_email')
            msg['To'] = to_email
            
            # Add parts
            text_part = MIMEText(text_content or html_content, 'plain')
            html_part = MIMEText(html_content, 'html')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Send email
            server = smtplib.SMTP(
                self.email_config.get('smtp_server'),
                self.email_config.get('smtp_port', 587)
            )
            server.starttls()
            server.login(
                self.email_config.get('username'),
                self.email_config.get('password')
            )
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email notification sent to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False
    
    def get_user_notifications(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get user notifications"""
        notifications = []
        
        try:
            if self.redis_client:
                notifications_data = self.redis_client.lrange(
                    f"notifications:{user_id}", 0, limit - 1
                )
                
                for notification_json in notifications_data:
                    notifications.append(json.loads(notification_json))
                    
        except Exception as e:
            logger.error(f"Failed to get user notifications: {e}")
            
        return notifications
    
    def mark_notification_read(self, user_id: str, notification_id: str) -> bool:
        """Mark notification as read"""
        try:
            if self.redis_client:
                notifications = self.get_user_notifications(user_id)
                for notification in notifications:
                    if notification['id'] == notification_id:
                        notification['read'] = True
                        self.redis_client.lrem(
                            f"notifications:{user_id}", 1, json.dumps(notification)
                        )
                        self.redis_client.lpush(
                            f"notifications:{user_id}",
                            json.dumps(notification)
                        )
                        break
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {e}")
            return False
    
    def set_user_preferences(self, user_id: str, preferences: Dict) -> bool:
        """Set user notification preferences"""
        try:
            if self.redis_client:
                self.redis_client.hset(
                    f"{self.user_preferences_key}:{user_id}",
                    mapping=preferences
                )
            return True
            
        except Exception as e:
            logger.error(f"Failed to set user preferences: {e}")
            return False
    
    def get_user_preferences(self, user_id: str) -> Dict:
        """Get user notification preferences"""
        preferences = {}
        
        try:
            if self.redis_client:
                preferences_data = self.redis_client.hgetall(
                    f"{self.user_preferences_key}:{user_id}"
                )
                preferences = {k: v for k, v in preferences_data.items()}
                
        except Exception as e:
            logger.error(f"Failed to get user preferences: {e}")
            
        return preferences
    
    def send_repository_alert(self, user_id: str, repo_name: str, 
                            alert_type: str, details: Dict) -> bool:
        """Send repository change alert"""
        try:
            title = f"Repository Alert: {repo_name}"
            message = f"{alert_type} detected for {repo_name}"
            
            if alert_type == "new_stars":
                message = f"{repo_name} gained {details.get('new_stars', 0)} new stars!"
            elif alert_type == "new_issues":
                message = f"{repo_name} has {details.get('new_issues', 0)} new issues!"
            elif alert_type == "new_commits":
                message = f"{repo_name} has new commits!"
            
            return self.send_web_push(user_id, title, message, 
                                    url=details.get('url'))
            
        except Exception as e:
            logger.error(f"Failed to send repository alert: {e}")
            return False

# Notification templates
NOTIFICATION_TEMPLATES = {
    'repository_update': {
        'title': 'Repository Update',
        'message': 'Your repository {repo_name} has been updated'
    },
    'new_stars': {
        'title': 'New Stars!',
        'message': '{repo_name} gained {count} new stars'
    },
    'new_issues': {
        'title': 'New Issues',
        'message': '{repo_name} has {count} new issues'
    },
    'new_commits': {
        'title': 'New Commits',
        'message': '{repo_name} has new commits'
    }
}
