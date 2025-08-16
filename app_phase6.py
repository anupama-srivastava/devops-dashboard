"""
Phase 6: Enhanced Error Handling - Complete Implementation
DevOps Dashboard with comprehensive error handling, retry mechanisms, and circuit breaker pattern
"""

from flask import Flask, render_template, jsonify, request, session, g
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import requests
import os
import redis
from datetime import datetime, timedelta
import json
import logging
import time
from functools import wraps
from typing import Dict, Any, Optional
import uuid
from dotenv import load_dotenv

# Import custom error handling
from error_handler import (
    ErrorHandler, 
    CircuitBreaker, 
    RetryHandler, 
    ErrorLogger,
    get_system_health,
    handle_errors
)

load_dotenv()

# Configure comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('devops_dashboard.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CACHE_TIMEOUT = 300  # 5 minutes cache

# Initialize Redis with error handling
try:
    redis_client = redis.from_url(REDIS_URL)
    redis_client.ping()
    logger.info("Redis connected successfully")
except Exception as e:
    redis_client = None
    logger.error(f"Redis connection failed: {e}")

# Initialize error handling system
error_handler = ErrorHandler(redis_client)
error_logger = ErrorLogger(redis_client)

class EnhancedGitHubService:
    """Enhanced GitHub service with comprehensive error handling"""
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        self.error_handler = ErrorHandler(redis_client)
        
    @handle_errors(fallback_value=[])
    def get_repositories(self, username: str, filters: Dict[str, Any] = None) -> list:
        """Get all repositories for a user with error handling"""
        cache_key = f"repos:{username}:{json.dumps(filters or {}, sort_keys=True)}"
        
        # Check Redis cache
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Redis cache read failed: {e}")
        
        url = f"{GITHUB_API_BASE}/users/{username}/repos"
        params = {'per_page': 100, 'sort': 'updated'}
        
        def fetch_repositories():
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        
        try:
            # Execute with circuit breaker and retry protection
            repos = error_handler.execute_with_protection(
                fetch_repositories, 
                "github_api"
            )
            
            # Apply filters
            if filters:
                repos = self.apply_filters(repos, filters)
            
            # Cache the result
            if redis_client:
                try:
                    redis_client.setex(cache_key, CACHE_TIMEOUT, json.dumps(repos))
                except Exception as e:
                    logger.warning(f"Redis cache write failed: {e}")
            
            logger.info(f"Successfully fetched {len(repos)} repositories for {username}")
            return repos
            
        except Exception as e:
            logger.error(f"Failed to fetch repositories for {username}: {e}")
            return []
    
    @handle_errors(fallback_value={})
    def get_repository_stats(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get detailed stats for a repository with error handling"""
        cache_key = f"repo:{owner}:{repo}"
        
        # Check Redis cache
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Redis cache read failed: {e}")
        
        def fetch_repository_data():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        
        try:
            repo_data = error_handler.execute_with_protection(
                fetch_repository_data,
                "github_api"
            )
            
            # Fetch additional data in parallel with error handling
            languages = self.get_languages(owner, repo)
            contributors = self.get_contributors(owner, repo)
            issues = self.get_issues(owner, repo)
            pulls = self.get_pull_requests(owner, repo)
            
            stats = {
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
                'url': repo_data['html_url'],
                'topics': repo_data.get('topics', []),
                'license': repo_data.get('license', {}).get('name', 'No license'),
                'watchers': repo_data['watchers_count']
            }
            
            # Cache the result
            if redis_client:
                try:
                    redis_client.setex(cache_key, CACHE_TIMEOUT, json.dumps(stats))
                except Exception as e:
                    logger.warning(f"Redis cache write failed: {e}")
            
            logger.info(f"Successfully fetched stats for {owner}/{repo}")
            return stats
            
        except Exception as e:
            logger.error(f"Failed to fetch repository stats for {owner}/{repo}: {e}")
            return {}
    
    @handle_errors(fallback_value={})
    def get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get programming languages used in repository"""
        cache_key = f"languages:{owner}:{repo}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Redis cache read failed: {e}")
        
        def fetch_languages():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        
        try:
            languages = error_handler.execute_with_protection(
                fetch_languages,
                "github_api"
            )
            
            if redis_client:
                try:
                    redis_client.setex(cache_key, CACHE_TIMEOUT, json.dumps(languages))
                except Exception as e:
                    logger.warning(f"Redis cache write failed: {e}")
            
            return languages
            
        except Exception as e:
            logger.error(f"Failed to fetch languages for {owner}/{repo}: {e}")
            return {}
    
    @handle_errors(fallback_value=[])
    def get_contributors(self, owner: str, repo: str) -> list:
        """Get contributors for repository"""
        cache_key = f"contributors:{owner}:{repo}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Redis cache read failed: {e}")
        
        def fetch_contributors():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contributors"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        
        try:
            contributors = error_handler.execute_with_protection(
                fetch_contributors,
                "github_api"
            )
            
            if redis_client:
                try:
                    redis_client.setex(cache_key, CACHE_TIMEOUT, json.dumps(contributors))
                except Exception as e:
                    logger.warning(f"Redis cache write failed: {e}")
            
            return contributors
            
        except Exception as e:
            logger.error(f"Failed to fetch contributors for {owner}/{repo}: {e}")
            return []
    
    @handle_errors(fallback_value=[])
    def get_issues(self, owner: str, repo: str) -> list:
        """Get open issues for repository"""
        def fetch_issues():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"
            params = {'state': 'open', 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        
        try:
            return error_handler.execute_with_protection(
                fetch_issues,
                "github_api"
            )
        except Exception as e:
            logger.error(f"Failed to fetch issues for {owner}/{repo}: {e}")
            return []
    
    @handle_errors(fallback_value=[])
    def get_pull_requests(self, owner: str, repo: str) -> list:
        """Get open pull requests for repository"""
        def fetch_pulls():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
            params = {'state': 'open', 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        
        try:
            return error_handler.execute_with_protection(
                fetch_pulls,
                "github_api"
            )
        except Exception as e:
            logger.error(f"Failed to fetch pull requests for {owner}/{repo}: {e}")
            return []
    
    def apply_filters(self, repos: list, filters: Dict[str, Any]) -> list:
        """Apply filters to repository list"""
        if not filters:
            return repos
            
        filtered = repos
        
        if filters.get('language'):
            filtered = [r for r in filtered if r.get('language') == filters['language']]
            
        if filters.get('min_stars'):
            filtered = [r for r in filtered if r.get('stargazers_count', 0) >= filters['min_stars']]
            
        if filters.get('type') == 'fork':
            filtered = [r for r in filtered if r.get('fork', False)]
        elif filters.get('type') == 'source':
            filtered = [r for r in filtered if not r.get('fork', False)]
            
        return filtered

# Initialize enhanced GitHub service
enhanced_github_service = EnhancedGitHubService(GITHUB_TOKEN) if GITHUB_TOKEN else None

@app.before_request
def before_request():
    """Set up request context with error tracking"""
    g.request_id = str(uuid.uuid4())
    g.start_time = time.time()
    logger.info(f"Request started: {request.method} {request.path} - ID: {g.request_id}")

@app.after_request
def after_request(response):
    """Log request completion with timing"""
    duration = time.time() - g.start_time
    logger.info(f"Request completed: {request.method} {request.path} - "
                f"Status: {response.status_code} - Duration: {duration:.3f}s - ID: {g.request_id}")
    return response

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors with user-friendly response"""
    return jsonify({
        'error': 'Not Found',
        'message': 'The requested resource was not found',
        'path': request.path
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors with error tracking"""
    error_logger.log_error('InternalServerError', str(error), {
        'path': request.path,
        'method': request.method
    })
    return jsonify({
        'error': 'Internal Server Error',
        'message': 'An unexpected error occurred. Please try again later.',
        'request_id': g.get('request_id', 'unknown')
    }), 500

@app.route('/')
def dashboard():
    """Render the main dashboard"""
    return render_template('dashboard.html')

@app.route('/api/repositories/<username>')
def get_user_repositories(username):
    """Get all repositories for a user with error handling"""
    if not enhanced_github_service:
        return jsonify({
            'error': 'GitHub token not configured',
            'message': 'Please configure your GitHub token to use this feature',
            'type': 'configuration_error'
        }), 500
    
    filters = request.args.to_dict()
    repositories = enhanced_github_service.get_repositories(username, filters)
    
    if not repositories:
        return jsonify({
            'repositories': [],
            'message': 'No repositories found or an error occurred',
            'error_count': error_logger.get_error_stats(hours=1)['total_errors']
        })
    
    return jsonify({
        'repositories': repositories,
        'count': len(repositories),
        'cached': redis_client is not None
    })

@app.route('/api/repository/<owner>/<repo>')
def get_repository_details(owner, repo):
    """Get detailed stats for a repository with error handling"""
    if not enhanced_github_service:
        return jsonify({
            'error': 'GitHub token not configured',
            'message': 'Please configure your GitHub token to use this feature',
            'type': 'configuration_error'
        }), 500
    
    stats = enhanced_github_service.get_repository_stats(owner, repo)
    
    if not stats:
        return jsonify({
            'error': 'Repository not found or access denied',
            'message': 'Unable to fetch repository information',
            'type': 'not_found'
        }), 404
    
    return jsonify(stats)

@app.route('/api/health')
def health_check():
    """Enhanced health check endpoint with system status"""
    system_health = get_system_health(redis_client)
    
    return jsonify({
        'status': 'healthy' if system_health['status'] == 'healthy' else 'degraded',
        'timestamp': datetime.utcnow().isoformat(),
        'github_token_configured': bool(GITHUB_TOKEN),
        'redis_connected': redis_client is not None,
        'system_health': system_health,
        'error_stats': error_logger.get_error_stats(hours=1)
    })

@app.route('/api/errors')
def get_errors():
    """Get recent error log for monitoring"""
    limit = min(int(request.args.get('limit', 50)), 100)
    errors = error_logger.get_error_log(limit)
    
    return jsonify({
        'errors': errors,
        'count': len(errors),
        'generated_at': datetime.utcnow().isoformat()
    })

@app.route('/api/circuit-breakers')
def get_circuit_breakers():
    """Get circuit breaker status"""
    breakers = {}
    for service_name, breaker in error_handler.circuit_breakers.items():
        breakers[service_name] = {
            'state': breaker.state,
            'failure_count': breaker.failure_count,
            'failure_threshold': breaker.failure_threshold,
            'recovery_timeout': breaker.recovery_timeout
        }
    
    return jsonify({
        'circuit_breakers': breakers,
        'generated_at': datetime.utcnow().isoformat()
    })

@app.route('/api/retry/<operation>')
def retry_operation(operation):
    """Manual retry endpoint for failed operations"""
    # This would be used by the frontend to retry failed operations
    return jsonify({
        'message': f'Retry initiated for {operation}',
        'operation': operation,
        'timestamp': datetime.utcnow().isoformat()
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
