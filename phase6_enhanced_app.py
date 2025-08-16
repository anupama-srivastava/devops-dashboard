"""
Phase 6 Enhanced Application - Complete Error Handling Integration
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
    execute_with_protection,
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
            repos = self.error_handler.execute_with_protection(
                fetch_repositories, 
                "github_api",
                *(), 
                **{}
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
            error_response = self.error_handler.handle_api_error(e, {
                'operation': 'get_repositories',
                'username': username,
                'filters': filters
            })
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
            repo_data = self.error_handler.execute_with_protection(
                fetch_repository_data,
                "github_api",
                *(), 
                **{}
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
            error_response = self.error_handler.handle_api_error(e, {
                'operation': 'get_repository_stats',
                'owner': owner,
                'repo': repo
            })
            return {}
    
    @handle_errors(fallback_value={})
    def get_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """Get programming languages with error handling"""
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
            languages = self.error_handler.execute_with_protection(
                fetch_languages,
                "github_api",
                *(), 
                **{}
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
        """Get contributors with error handling"""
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
            contributors = self.error_handler.execute_with_protection(
                fetch_contributors,
                "github_api",
                *(), 
                **{}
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
        """Get open issues with error handling"""
        def fetch_issues():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"
            params = {'state': 'open', 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        
        try:
            return self.error_handler.execute_with_protection(
                fetch_issues,
                "github_api",
                *(), 
                **{}
            )
        except Exception as e:
            logger.error(f"Failed to fetch issues for {owner}/{repo}: {e}")
            return []
    
    @handle_errors(fallback_value=[])
    def get_pull_requests(self, owner: str, repo: str) -> list:
        """Get open pull requests with error handling"""
        def fetch_pulls():
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
            params = {'state': 'open', 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)
