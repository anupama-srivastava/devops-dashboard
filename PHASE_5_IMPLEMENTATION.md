# Phase 5: Notification System Implementation Guide

## Overview
Phase 5 implements a comprehensive notification system for the DevOps Dashboard, including web push notifications, email notifications, and real-time alerts for repository changes.

## Features Implemented

### 1. Web Push Notifications
- **Service Worker**: Handles background notifications and offline functionality
- **Permission Management**: User-friendly permission requests
- **Custom Actions**: Interactive notifications with action buttons
- **Offline Support**: Notifications work even when the app is closed

### 2. Email Notifications
- **SMTP Integration**: Configurable email settings
- **Template Support**: Rich HTML email templates
- **User Preferences**: Granular control over email notifications

### 3. Repository Alerts
- **Real-time Monitoring**: Track changes in repositories
- **Multiple Alert Types**:
  - New stars
  - New issues
  - New commits
  - New pull requests
- **Customizable Thresholds**: Set minimum values for alerts

### 4. Notification Preferences
- **User Settings**: Web interface for managing preferences
- **Granular Control**: Enable/disable specific notification types
- **Email Configuration**: Set email address and preferences

### 5. Notification History
- **Persistent Storage**: Redis-based notification storage
- **History View**: Browse past notifications
- **Mark as Read**: Manage notification status

## API Endpoints

### Notification Registration
```
POST /api/notifications/register
{
  "user_id": "user_123",
  "preferences": {
    "web_push_enabled": true,
    "email_enabled": false,
    "email": "user@example.com"
  }
}
```

### Get Notifications
```
GET /api/notifications/{user_id}?limit=50
```

### Update Preferences
```
POST /api/notifications/preferences/{user_id}
{
  "web_push_enabled": true,
  "email_enabled": true,
  "new_stars_alert": true,
  "new_issues_alert": true,
  "new_commits_alert": true,
  "new_prs_alert": true
}
```

### Send Test Notification
```
POST /api/notifications/send
{
  "user_id": "user_123",
  "title": "Test Notification",
  "message": "This is a test message",
  "type": "web_push"
}
```

### Repository Alerts
```
POST /api/notifications/alert
{
  "user_id": "user_123",
  "repo_name": "my-repo",
  "alert_type": "new_stars",
  "details": {
    "new_stars": 5,
    "url": "https://github.com/user/repo"
  }
}
```

## Setup Instructions

### 1. Environment Configuration
Create a `.env` file with the following variables:

```bash
# GitHub API
GITHUB_TOKEN=your_github_token_here

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379

# Email Configuration (for email notifications)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
FROM_EMAIL=your_email@gmail.com

# Security
SECRET_KEY=your_secret_key_here
```

### 2. Install Dependencies
```bash
pip install -r requirements_phases_5_6_7.txt
```

### 3. Start Redis Server
```bash
# On macOS
brew install redis
brew services start redis

# On Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis

# On Windows
# Download and install Redis from https://redis.io/download
```

### 4. Run the Application
```bash
# Using the Phase 5 enhanced app
python app_phase5.py

# Or rename it to app.py
cp app_phase5.py app.py
python app.py
```

## Usage Guide

### 1. Enable Notifications
1. Navigate to `/notifications`
2. Click "Enable Notifications"
3. Allow browser notifications when prompted
4. Configure your preferences

### 2. Set Up Email Notifications
1. Go to notification settings
2. Enable "Email Notifications"
3. Enter your email address
4. Save preferences

### 3. Configure Repository Alerts
1. In notification settings, enable desired alert types:
   - New stars
   - New issues
   - New commits
   - New pull requests
2. Set thresholds if needed
3. Save preferences

### 4. Test Notifications
1. Use the "Test Notification" button on the dashboard
2. Or use the API endpoint to send test notifications

## Browser Compatibility
- **Chrome**: Full support
- **Firefox**: Full support
- **Safari**: Partial support (no service worker)
- **Edge**: Full support

## Security Considerations
- **HTTPS Required**: Web push notifications require HTTPS
- **User Consent**: All notifications require explicit user permission
- **Data Privacy**: No sensitive data stored in notifications
- **Rate Limiting**: Built-in rate limiting for notifications

## Troubleshooting

### Common Issues

1. **Notifications not working**
   - Check browser permissions
   - Ensure HTTPS is enabled
   - Verify service worker registration

2. **Email notifications failing**
   - Check SMTP configuration
   - Verify email credentials
   - Check spam folder

3. **Redis connection issues**
   - Ensure Redis is running
   - Check connection settings
   - Verify firewall rules

### Debug Mode
Enable debug logging by setting:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Testing

### Manual Testing
1. **Web Push**: Use the test notification feature
2. **Email**: Send test email notifications
3. **Repository Alerts**: Monitor a repository for changes
4. **Preferences**: Test saving and loading preferences

### Automated Testing
```bash
# Run tests
python -m pytest test_notifications.py
```

## Future Enhancements
- **Mobile Push**: Integration with mobile push services
- **Slack Integration**: Send notifications to Slack channels
- **Webhook Support**: Custom webhook endpoints
- **Scheduled Reports**: Daily/weekly summary emails
- **Advanced Filtering**: Complex notification rules

## Support
For issues or questions, please check:
1. Browser console for errors
2. Server logs for backend issues
3. Redis logs for caching issues
4. Email server logs for delivery issues
