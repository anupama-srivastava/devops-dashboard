"""
Enhanced DevOps Dashboard with comprehensive error handling, validation, caching, and security features.
"""

from flask import Flask, render_template, jsonify, request, session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import requests
import os
import redis
import json
import logging
from datetime import datetime, timedelta
from functools import wraps
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import re
from werkzeug.exceptions import BadRequest, NotFound, InternalServerError

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
CORS(app)

# Initialize rate limiter
limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Ensure logs directory exists
os.makedirs('logs', exist_ok=True)

# Redis configuration
redis_client = None
try:
    redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    redis_client = redis.from_url(redis_url)
    redis_client.ping()
    logger.info("Redis connected successfully")
except Exception as e:
    logger.warning(f"Redis connection failed: {e}. Caching disabled.")

# Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
CACHE_TIMEOUT = int(os.getenv('CACHE_TIMEOUT', 300))
RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))

class ValidationError(Exception):
    """Custom validation error"""
    pass

class GitHubService:
    """Enhanced GitHub service with error handling and caching"""
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'DevOps-Dashboard/1.0'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def validate_username(self, username: str) -> bool:
        """Validate GitHub username format"""
        if not username or not isinstance(username, str):
            return False
        # GitHub username rules: alphanumeric and hyphens, max 39 chars
        pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$'
        return bool(re.match(pattern, username)) and len(username) <= 39
    
    def validate_repository(self, repo: str) -> bool:
        """Validate repository name format"""
        if not repo or not isinstance(repo, str):
            return False
        # GitHub repository name rules
        pattern = r'^[a-zA-Z0-9_.-]+$'
        return bool(re.match(pattern, repo)) and len(repo) <= 100
    
    def get_cache_key(self, *args) -> str:
        """Generate cache key for function calls"""
        return f"github_api:{':'.join(str(arg) for arg in args)}"
    
    def cached_request(self, cache_key: str, url: str, params: Dict = None) -> Optional[Dict]:
        """Make cached API request"""
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    logger.info(f"Cache hit for {cache_key}")
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Cache read error: {e}")
        
        try:
            response = self.session.get(url, params=params or {})
            response.raise_for_status()
            data = response.json()
            
            if redis_client:
                try:
                    redis_client.setex(
                        cache_key,
                        CACHE_TIMEOUT,
                        json.dumps(data)
                    )
                    logger.info(f"Cached response for {cache_key}")
                except Exception as e:
                    logger.warning(f"Cache write error: {e}")
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def get_repositories(self, username: str) -> list:
        """Get all repositories for a user with validation"""
        if not self.validate_username(username):
            raise ValidationError("Invalid username format")
        
        url = f"{GITHUB_API_BASE}/users/{username}/repos"
        params = {'per_page': 100, 'sort': 'updated'}
        
        cache_key = self.get_cache_key('repos', username)
        return self.cached_request(cache_key, url, params) or []
    
    def get_repository_stats(self, owner: str, repo: str) -> Optional[Dict]:
        """Get detailed stats for a repository with validation"""
        if not self.validate_username(owner):
            raise ValidationError("Invalid owner username format")
        if not self.validate_repository(repo):
            raise ValidationError("Invalid repository name format")
        
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
        cache_key = self.get_cache_key('repo', owner, repo)
        
        repo_data = self.cached_request(cache_key, url)
        if not repo_data:
            return None
        
        # Get additional stats
        languages = self.get_languages(owner, repo)
        contributors = self.get_contributors(owner, repo)
        issues = self.get_issues(owner, repo)
        pulls = self.get_pull_requests(owner, repo)
        
        return {
            'name': repo_data.get('name'),
            'description': repo_data.get('description'),
            'stars': repo_data.get('stargazers_count', 0),
            'forks': repo_data.get('forks_count', 0),
            'open_issues': repo_data.get('open_issues_count', 0),
            'size': repo_data.get('size', 0),
            'created_at': repo_data.get('created_at'),
            'updated_at': repo_data.get('updated_at'),
            'pushed_at': repo_data.get('pushed_at'),
            'language': repo_data.get('language'),
            'languages': languages,
            'contributors': contributors,
            'issues': issues,
            'pull_requests': pulls,
            'url': repo_data.get('html_url'),
            'owner': owner
        }
    
    def get_languages(self, owner: str, repo: str) -> Dict:
        """Get programming languages used in repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
        cache_key = self.get_cache_key('languages', owner, repo)
        return self.cached_request(cache_key, url) or {}
    
    def get_contributors(self, owner: str, repo: str) -> list:
        """Get contributors for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contributors"
        cache_key = self.get_cache_key('contributors', owner, repo)
        return self.cached_request(cache_key, url) or []
    
    def get_issues(self, owner: str, repo: str) -> list:
        """Get open issues for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"
        params = {'state': 'open', 'per_page': 100}
        cache_key = self.get_cache_key('issues', owner, repo)
        return self.cached_request(cache_key, url, params) or []
    
    def get_pull_requests(self, owner: str, repo: str) -> list:
        """Get open pull requests for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
        params = {'state': 'open', 'per_page': 100}
        cache_key = self.get_cache_key('pulls', owner, repo)
        return self.cached_request(cache_key, url, params) or []

# Initialize GitHub service
github_service = GitHubService(GITHUB_TOKEN) if GITHUB_TOKEN else None

# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    logger.warning(f"404 error: {request.url}")
    if request.is_json:
        return jsonify({'error': 'Resource not found'}), 404
    return render_template('error.html', error_code=404, error_message='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"500 error: {request.url} - {str(error)}")
    if request.is_json:
        return jsonify({'error': 'Internal server error'}), 500
    return render_template('error.html', error_code=500, error_message='Internal server error'), 500

@app.errorhandler(BadRequest)
def bad_request(error):
    """Handle 400 errors"""
    logger.warning(f"400 error: {request.url} - {str(error)}")
    if request.is_json:
        return jsonify({'error': 'Bad request'}), 400
    return render_template('error.html', error_code=400, error_message='Bad request'), 400

# Security headers middleware
@app.after_request
def add_security_headers(response):
    """Add security headers to all responses"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return response

# Routes
@app.route('/')
def dashboard():
    """Render the main dashboard"""
    return render_template('dashboard.html')

@app.route('/api/repositories/<username>')
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE} per minute")
def get_user_repositories(username):
    """Get all repositories for a user with validation"""
    if not github_service:
        logger.error("GitHub service not initialized")
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    try:
        repositories = github_service.get_repositories(username)
        return jsonify(repositories)
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error fetching repositories: {e}")
        return jsonify({'error': 'Failed to fetch repositories'}), 500

@app.route('/api/repository/<owner>/<repo>')
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE} per minute")
def get_repository_details(owner, repo):
    """Get detailed stats for a repository with validation"""
    if not github_service:
        logger.error("GitHub service not initialized")
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    try:
        stats = github_service.get_repository_stats(owner, repo)
        if stats:
            return jsonify(stats)
        else:
            return jsonify({'error': 'Repository not found'}), 404
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error fetching repository stats: {e}")
        return jsonify({'error': 'Failed to fetch repository stats'}), 500

@app.route('/api/health')
def health_check():
    """Enhanced health check endpoint"""
    health_data = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'github_token_configured': bool(GITHUB_TOKEN),
        'redis_connected': redis_client is not None,
        'uptime': time.time()
    }
    
    if redis_client:
        try:
            health_data['cache_keys'] = len(redis_client.keys('github_api:*'))
        except:
            health_data['cache_keys'] = 0
    
    return jsonify(health_data)

@app.route('/api/cache/stats')
def cache_stats():
    """Get cache statistics"""
    if not redis_client:
        return jsonify({'error': 'Redis not available'}), 503
    
    try:
        keys = redis_client.keys('github_api:*')
        stats = {
            'total_keys': len(keys),
            'cache_hits': redis_client.get('cache_hits') or 0,
            'cache_misses': redis_client.get('cache_misses') or 0,
            'keys': [k.decode() for k in keys]
        }
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error getting cache stats: {e}")
        return jsonify({'error': 'Failed to get cache stats'}), 500

@app.route('/api/cache/clear', methods=['POST'])
def clear_cache():
    """Clear all cached data"""
    if not redis_client:
        return jsonify({'error': 'Redis not available'}), 503
    
    try:
        keys = redis_client.keys('github_api:*')
        for key in keys:
            redis_client.delete(key)
        logger.info("Cache cleared successfully")
        return jsonify({'message': 'Cache cleared successfully'})
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        return jsonify({'error': 'Failed to clear cache'}), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    app.run(debug=debug, host='0.0.0.0', port=port)
