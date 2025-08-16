from flask import Flask, render_template, jsonify, request, session, g
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from flask_compress import Compress
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import requests
import os
import redis
from datetime import datetime, timedelta
import json
from functools import lru_cache
import time
from dotenv import load_dotenv
import uuid
from collections import defaultdict
import threading
import schedule
from concurrent.futures import ThreadPoolExecutor
import asyncio
from werkzeug.middleware.proxy_fix import ProxyFix
import logging
from logging.handlers import RotatingFileHandler

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# Initialize extensions
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
Compress(app)

# Rate limiting
limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

# Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CACHE_TIMEOUT = 300

# Logging setup
if not os.path.exists('logs'):
    os.makedirs('logs')
file_handler = RotatingFileHandler('logs/devops_dashboard.log', maxBytes=10240000, backupCount=10)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(logging.INFO)
app.logger.addHandler(file_handler)
app.logger.setLevel(logging.INFO)
app.logger.info('DevOps Dashboard startup')

# Initialize Redis
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    redis_client.ping()
    app.logger.info("Redis connected successfully")
except:
    redis_client = None
    app.logger.warning("Redis not available, using in-memory cache")

class AdvancedGitHubService:
    def __init__(self, token):
        self.token = token
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'DevOps-Dashboard/1.0'
        }
        self.executor = ThreadPoolExecutor(max_workers=10)
    
    def get_repositories(self, username, filters=None):
        """Enhanced repository fetching with advanced filtering"""
        cache_key = f"repos_v2:{username}:{hash(str(sorted((filters or {}).items())))}"
        
        # Try Redis cache
        if redis_client:
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        
        url = f"{GITHUB_API_BASE}/users/{username}/repos"
        params = {'per_page': 100, 'sort': 'updated'}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            repos = response.json()
            
            # Apply advanced filters
            if filters:
                repos = self.apply_advanced_filters(repos, filters)
            
            # Enrich data
            repos = self.enrich_repository_data(repos)
            
            # Cache with TTL
            if redis_client:
                redis_client.setex(cache_key, CACHE_TIMEOUT, json.dumps(repos))
            
            return repos
        except requests.exceptions.RequestException as e:
            app.logger.error(f"Error fetching repositories: {e}")
            return []
    
    def apply_advanced_filters(self, repos, filters):
        """Apply sophisticated filtering logic"""
        filtered = repos
        
        # Language filter with multiple languages
        if filters.get('languages'):
            languages = [lang.lower() for lang in filters['languages']]
            filtered = [r for r in filtered if r['language'] and r['language'].lower() in languages]
        
        # Date range filter
        if filters.get('date_range'):
            start_date = datetime.fromisoformat(filters['date_range']['start'].replace('Z', '+00:00'))
            end_date = datetime.fromisoformat(filters['date_range']['end'].replace('Z', '+00:00'))
            filtered = [r for r in filtered 
                       if start_date <= datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')) <= end_date]
        
        # Size range filter
        if filters.get('size_range'):
            min_size = filters['size_range']['min']
            max_size = filters['size_range']['max']
            filtered = [r for r in filtered if min_size <= r['size'] <= max_size]
        
        # Star range filter
        if filters.get('star_range'):
            min_stars = filters['star_range']['min']
            max_stars = filters['star_range']['max']
            filtered = [r for r in filtered if min_stars <= r['stargazers_count'] <= max_stars]
        
        # Topic filter
        if filters.get('topics'):
            topics = [topic.lower() for topic in filters['topics']]
            filtered = [r for r in filtered 
                       if any(topic.lower() in [t.lower() for t in r.get('topics', [])] 
                             for topic in topics)]
        
        # Sorting
        sort_options = {
            'stars': 'stargazers_count',
            'forks': 'forks_countI've gathered the necessary information from both `app.py` and `enhanced_app.py`. Here's a summary of the current implementation and the proposed enhancement plan:

### Current Implementation Overview
- **Basic Functionality**: The application fetches GitHub repository data using the GitHub API and displays it on a dashboard.
- **Static Data**: The current implementation requires manual refreshes and lacks real-time updates.
- **Limited Interactivity**: Basic search functionality is available, but advanced filtering and sorting are not implemented.
- **Basic Charting**: The application has basic chart functionality but lacks interactivity and drill-down capabilities.
- **Session Management**: User sessions are managed, allowing for preferences and recent searches to be stored.

### Proposed Enhancement Plan
#### Phase 1: Real-time Updates & Advanced Features
1. **WebSocket Integration**: Implement real-time data updates using WebSockets for live notifications on repository changes.
2. **Advanced Filtering**: Add filters for language, size, and date range to enhance repository searches.
3. **Repository Comparison**: Implement a feature for side-by-side comparison of repositories.
4. **Interactive Charts**: Enhance charts with drill-down capabilities for detailed insights.
5. **User Preferences**: Allow users to save searches and preferences, improving personalization.
6. **Dark/Light Theme Toggle**: Implement a complete theme system for user interface customization.
7. **Mobile Improvements**: Enhance the responsive design for better mobile usability.
8. **Enhanced Caching**: Integrate Redis for caching with a time-to-live (TTL) for improved performance.
9. **Loading States**: Implement skeleton screens and progress indicators for better user experience during data loading.

#### Phase 2: Performance & UX Improvements
1. **Progressive Web App**: Enable offline capabilities for the application.
2. **Advanced Analytics**: Provide analytics on repository trends over time.
3. **Search History**: Implement features for recent searches and favorites.
4. **Export Features**: Allow users to export data in PDF and CSV formats.
5. **Notification System**: Implement web push notifications for updates.
6. **Advanced Error Handling**: Add retry mechanisms and fallbacks for better reliability.

### Next Steps
- Confirm the enhancement plan and gather any additional requirements or modifications.
- Begin implementing the features in a phased manner, starting with real-time updates and advanced filtering.

<ask_followup_question>
<question>Please confirm if I can proceed with this enhancement plan or if you have any additional requirements or modifications to suggest.</question>
</ask_followup_question>
