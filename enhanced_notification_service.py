"""
Enhanced Notification Service for DevOps Dashboard - Phase 5 Implementation
Provides web push notifications, email notifications, and real-time alerts
"""

import jwt
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import redis
import uuid
from typing import Dict, List, Optional
import logging
import json
import requests
from flask import current_app

logger = logging.getLogger(__name__)

class EnhancedNotificationService:
    def __init__(self, redis_client=None, email_config=None, push_config=None):
        self.redis_client = redis_client
        self.email_config = email_config or {}
        self.push_config = push_config or {}
        self.notification_queue = "notifications:queue"
        self.user_preferences_key = "notifications:preferences"
        self.notification_history_key = "notifications:history"
        
    def send_web_push(self, user_id: str, title: str, message: str, 
                     url: str = None, icon: str = None, actions: List[Dict] = None) -> bool:
        """Send web push notification to user"""
        try:
            notification = {
                'id': str(uuid.uuid4()),
                'user_id': user_id,
                'title': title,
                'message': message,
                'url': url,
                'icon': icon or 'https://devops-dashboard.local/static/icons/icon-192x192.png',
                'actions': actions or [],
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'web_push',
                'status': 'pending'
            }
            
            # Store notification
            if self.redis_client:
                self.redis_client.lpush(
                    f"notifications:{user_id}",
                    json.dumps(notification)
                )
                self.redis_client.ltrim(f"notifications:{user_id}", 0, 99)
                
                # Add to notification history
                self.redis_client.lpush(
                    f"{self.notification_history_key}:{user_id}",
                    json.dumps(notification)
                )
                self.redis_client.ltrim(f"{self.notification_history_key}:{user_id}", 0, 999)
            
            # Send via web push service
            self._send_push_via_service(notification)
            
            logger.info(f"Web push notification sent to user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send web push notification: {e}")
            return False
    
    def _send_push_via_service(self, notification: Dict) -> bool:
        """Send push notification via web push service"""
        try:
            # This would integrate with actual web push service
            # For now, we'll simulate the push notification
            logger.info(f"Simulating web push: {notification['title']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send push via service: {e}")
            return False
    
    def send_email_notification(self, to_email: str, subject: str, 
                              html_content: str, text_content: str = None, 
                              template: str = None, context: Dict = None) -> bool:
        """Send email notification with template support"""
        if not self.email_config:
            logger.warning("Email configuration not provided")
            return False
            
        try:
            # Email configuration
            smtp_server = self.email_config.get('smtp_server', 'smtp.gmail.com')
            smtp_port = self.email_config.get('smtp_port', 587)
            username = self.email_config.get('username')
            password = self.email_config.get('password')
            from_email = self.email_config.get('from_email', username)
            
            if not all([username, password]):
                logger.error("Email credentials not configured")
                return False
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = from_email
            msg['To'] = to_email
            
            # Text content
            text_part = MIMEText(text_content or html_content, 'plain')
            msg.attach(text_part)
            
            # HTML content
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Send email
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email notification sent to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False
    
    def send_repository_alert(self, user_id: str, repo_name: str, 
                            alert_type: str, details: Dict) -> bool:
        """Send repository change alert"""
        try:
            title = f"Repository Alert: {repo_name}"
            
            if alert_type == "new_stars":
                message = f"{repo_name} gained {details.get('new_stars', 0)} new stars!"
            elif alert_type == "new_issues":
                message = f"{repo_name} has {details.get('new_issues', 0)} new issues!"
            elif alert_type == "new_commits":
                message = f"{repo_name} has new commits!"
            elif alert_type == "new_pull_requests":
                message = f"{repo_name} has {details.get('new_prs', 0)} new pull requests!"
            else:
                message = f"{alert_type} detected for {repo_name}"
            
            # Send based on user preferences
            preferences = self.get_user_preferences(user_id)
            
            if preferences.get('web_push_enabled', True):
                self.send_web_push(user_id, title, message, url=details.get('url'))
                
            if preferences.get('email_enabled', True):
                self.send_email_notification(
                    preferences.get('email', ''),
                    title,
                    message,
                    text_content=message
                )
                
            return True
            
        except Exception as e:
            logger.error(f"Failed to send repository alert: {e}")
            return False
    
    def get_user_preferences(self, user_id: str) -> Dict:
        """Get user notification preferences"""
        if not self.redis_client:
            return {}
            
        try:
            preferences = self.redis_client.hgetall(f"{self.user_preferences_key}:{user_id}")
            return {k.decode('utf-8'): v.decode('utf-8') for k, v in preferences.items()}
            
        except Exception as e:
            logger.error(f"Failed to get user preferences: {e}")
            return {}
    
    def set_user_preferences(self, user_id: str, preferences: Dict) -> bool:
        """Set user notification preferences"""
        if not self.redis_client:
            return False
            
        try:
            self.redis_client.hset(
                f"{self.user_preferences_key}:{user_id}",
                mapping=preferences
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to set user preferences: {e}")
            return False
    
    def get_user_notifications(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get user notifications"""
        if not self.redis_client:
            return []
            
        try:
            notifications = self.redis_client.lrange(
                f"{self.notification_history_key}:{user_id}",
                0,
                limit - 1
            )
            
            return [json.loads(notification) for notification in notifications]
            
        except Exception as e:
            logger.error(f"Failed to get user notifications: {e}")
            return []
    
    def mark_notification_read(self, user_id: str, notification_id: str) -> bool:
        """Mark notification as read"""
        if not self.redis_client:
            return False
            
        try:
            notifications = self.get_user_notifications(user_id)
            for notification in notifications:
                if notification['id'] == notification_id:
                    notification['read'] = True
                    self.redis_client.lrem(
                        f"{self.notification_history_key}:{user_id}",
                        1,
                        json.dumps(notification)
                    )
                    self.redis_client.lpush(
                        f"{self.notification_history_key}:{user_id}",
                        json.dumps(notification)
                    )
                    break
            return True
            
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {e}")
            return False
    
    def create_notification_template(self, template_name: str, context: Dict) -> Dict:
        """Create notification template"""
        templates = {
            'repository_update': {
                'title': 'Repository Update',
                'message': 'Your repository {repo_name} has been updated',
                'actions': [
                    {'action': 'view', 'title': 'View Repository', 'url': '{repo_url}'},
                    {'action': 'dismiss', 'title': 'Dismiss'}
                ]
            },
            'new_stars': {
                'title': 'New Stars!',
                'message': '{repo_name} gained {count} new stars!',
                'actions': [
                    {'action': 'view', 'title': 'View Repository', 'url': '{repo_url}'},
                    {'action': 'share', 'title': 'Share', 'url': '{share_url}'}
                ]
            },
            'security_alert': {
                'title': 'Security Alert',
                'message': 'Security issue detected for {repo_name}',
                'actions': [
                    {'action': 'view', 'title': 'View Details', 'url': '{details_url}'},
                    {'action': 'dismiss', 'title': 'Dismiss'}
                ]
            }
        }
        
        return templates.get(template_name, {})
    
    def send_bulk_notifications(self, user_ids: List[str], notification: Dict) -> bool:
        """Send bulk notifications to multiple users"""
        success_count = 0
        
        for user_id in user_ids:
            if self.send_web_push(user_id, notification['title'], notification['message']):
                success_count += 1
        
        return success_count == len(user_ids)
    
    def schedule_notifications(self, user_id: str, schedule: Dict) -> bool:
        """Schedule notifications for later delivery"""
        if not self.redis_client:
            return False
            
        try:
            schedule_key = f"notification_schedule:{user_id}"
            self.redis_client.zadd(schedule_key, {json.dumps(schedule): schedule['timestamp']})
            return True
            
        except Exception as e:
            logger.error(f"Failed to schedule notifications: {e}")
            return False
    
    def get_notification_stats(self, user_id: str) -> Dict:
        """Get notification statistics"""
        if not self.redis_client:
            return {}
            
        try:
            notifications = self.get_user_notifications(user_id)
            
            stats = {
                'total': len(notifications),
                'unread': len([n for n in notifications if not n.get('read', False)]),
                'types': {},
                'last_notification': None
            }
            
            for notification in notifications:
                notification_type = notification.get('type', 'unknown')
                stats['types'][notification_type] = stats['types'].get(notification_type, 0) + 1
                
                if not stats['last_notification'] or notification['timestamp'] > stats['last_notification']:
                    stats['last_notification'] = notification['timestamp']
                    
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get notification stats: {e}")
            return {}
    
    def cleanup_old_notifications(self, days: int = 30) -> bool:
        """Clean up old notifications"""
        if not self.redis_client:
            return False
            
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            # This would be implemented with Redis cleanup
            return True
            
        except Exception as e:
            logger.error(f"Failed to cleanup old notifications: {e}")
            return False
