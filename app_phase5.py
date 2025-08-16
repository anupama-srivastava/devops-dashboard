from flask import Flask, render_template, jsonify, request, session
from flask_cors import CORS
import requests
import os
from datetime import datetime, timedelta
import json
from functools import lru_cache
import time
from dotenv import load_dotenv
import redis
import uuid
from typing import Dict, List, Optional
from enhanced_notification_service import EnhancedNotificationService

load_dotenv()

app = Flask(__name__)
CORS(app)
app.secret_key = os.getenv('SECRET_KEY', 'devops-dashboard-secret')

# Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
CACHE_TIMEOUT = 300  # 5 minutes cache

# Redis configuration
redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=0,
    decode_responses=True
)

# Email configuration
email_config = {
    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    'smtp_port': int(os.getenv('SMTP_PORT', 587)),
    'username': os.getenv('EMAIL_USERNAME'),
    'password': os.getenv('EMAIL_PASSWORD'),
    'from_email': os.getenv('FROM_EMAIL')
}

# Initialize notification service
notification_service = EnhancedNotificationService(
    redis_client=redis_client,
    email_config=email_config
)

class GitHubService:
    def __init__(self, token):
        self.token = token
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def get_repositories(self, username):
        """Get all repositories for a user"""
        url = f"{GITHUB_API_BASE}/users/{username}/repos"
        params = {'per_page': 100, 'sort': 'updated'}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching repositories: {e}")
            return []
    
    def get_repository_stats(self, owner, repo):
        """Get detailed stats for a specific repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            repo_data = response.json()
            
            # Get additional stats
            languages = self.get_languages(owner, repo)
            contributors = self.get_contributors(owner, repo)
            issues = self.get_issues(owner, repo)
            pulls = self.get_pull_requests(owner, repo)
            
            return {
                'name': repo_data['name'],
                'description': repo_data['description'],
                'stars': repo_data['stargazers_count'],
                'forks': repo_data['forks_count'],
                'open_issues': repo_data['open_issues_count'],
                'size': repo_data['size'],
                'created_at': repo_data['created_at'],
                'updated_at': repo_data['updated_at'],
                'pushed_at': repo_data['pushed_at'],
                'language': repo_data['language'],
                'languages': languages,
                'contributors': contributors,
                'issues': issues,
                'pull_requests': pulls,
                'url': repo_data['html_url']
            }
        except requests.exceptions.RequestException as e:
            print(f"Error fetching repository stats: {e}")
            return None
    
    def get_languages(self, owner, repo):
        """Get programming languages used in repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}
    
    def get_contributors(self, owner, repo):
        """Get contributors for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contributors"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []
    
    def get_issues(self, owner, repo):
        """Get open issues for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"
        params = {'state': 'open', 'per_page': 100}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []
    
    def get_pull_requests(self, owner, repo):
        """Get open pull requests for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
        params = {'state': 'open', 'per_page': 100}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []

# Initialize GitHub service
github_service = GitHubService(GITHUB_TOKEN) if GITHUB_TOKEN else None

@app.route('/')
def dashboard():
    """Render the main dashboard"""
    return render_template('dashboard.html')

@app.route('/notifications')
def notifications():
    """Render the notifications page"""
    return render_template('notifications.html')

@app.route('/api/repositories/<username>')
def get_user_repositories(username):
    """Get all repositories for a user"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    repositories = github_service.get_repositories(username)
    return jsonify(repositories)

@app.route('/api/repository/<owner>/<repo>')
def get_repository_details(owner, repo):
    """Get detailed stats for a repository"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    stats = github_service.get_repository_stats(owner, repo)
    if stats:
        return jsonify(stats)
    else:
        return jsonify({'error': 'Repository not found'}), 404

# Notification API endpoints
@app.route('/api/notifications/register', methods=['POST'])
def register_notification():
    """Register for notifications"""
    try:
        data = request.json
        user_id = data.get('user_id', str(uuid.uuid4()))
        preferences = data.get('preferences', {})
        
        # Store user preferences
        notification_service.set_user_preferences(user_id, preferences)
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'message': 'Notifications registered successfully'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/preferences/<user_id>', methods=['GET', 'POST'])
def notification_preferences(user_id):
    """Get or set notification preferences"""
    try:
        if request.method == 'GET':
            preferences = notification_service.get_user_preferences(user_id)
            return jsonify(preferences)
        else:
            preferences = request.json
            success = notification_service.set_user_preferences(user_id, preferences)
            return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/<user_id>')
def get_notifications(user_id):
    """Get user notifications"""
    try:
        limit = int(request.args.get('limit', 50))
        notifications = notification_service.get_user_notifications(user_id, limit)
        return jsonify(notifications)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/<user_id>/<notification_id>/read', methods=['POST'])
def mark_notification_read(user_id, notification_id):
    """Mark notification as read"""
    try:
        success = notification_service.mark_notification_read(user_id, notification_id)
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/send', methods=['POST'])
def send_notification():
    """Send notification to user"""
    try:
        data = request.json
        user_id = data.get('user_id')
        title = data.get('title')
        message = data.get('message')
        notification_type = data.get('type', 'web_push')
        
        if notification_type == 'web_push':
            success = notification_service.send_web_push(
                user_id, title, message, 
                url=data.get('url'), 
                icon=data.get('icon'),
                actions=data.get('actions')
            )
        elif notification_type == 'email':
            success = notification_service.send_email_notification(
                data.get('email'),
                title,
                data.get('html_content', message),
                data.get('text_content', message)
            )
        
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/alert', methods=['POST'])
def send_repository_alert():
    """Send repository alert"""
    try:
        data = request.json
        user_id = data.get('user_id')
        repo_name = data.get('repo_name')
        alert_type = data.get('alert_type')
        details = data.get('details', {})
        
        success = notification_service.send_repository_alert(
            user_id, repo_name, alert_type, details
        )
        
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/stats/<user_id>')
def get_notification_stats(user_id):
    """Get notification statistics"""
    try:
        stats = notification_service.get_notification_stats(user_id)
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'github_token_configured': bool(GITHUB_TOKEN),
        'redis_connected': redis_client.ping() if redis_client else False
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
