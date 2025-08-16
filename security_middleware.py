"""
Security Middleware for DevOps Dashboard
Provides security headers, rate limiting, and input validation
"""

import re
import time
from functools import wraps
from flask import request, jsonify, g
import logging
from typing import Dict, Any
import redis

logger = logging.getLogger(__name__)

class SecurityMiddleware:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.rate_limit_window = 3600  # 1 hour
        self.max_requests_per_hour = 100
        
    def add_security_headers(self, response):
        """Add security headers to response"""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://cdn.socket.io; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "font-src 'self' https://cdnjs.cloudflare.com; "
            "img-src 'self' data: https:; "
            "connect-src 'self' wss: https:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response
    
    def rate_limit_check(self, identifier: str) -> bool:
        """Check if request is within rate limits"""
        if not self.redis_client:
            return True
            
        try:
            key = f"rate_limit:{identifier}"
            current = self.redis_client.get(key)
            
            if not current:
                self.redis_client.setex(key, self.rate_limit_window, 1)
                return True
            
            count = int(current)
            if count >= self.max_requests_per_hour:
                return False
                
            self.redis_client.incr(key)
            return True
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            return True
    
    def sanitize_input(self, value: str, input_type: str = 'text') -> str:
        """Sanitize user input"""
        if not isinstance(value, str):
            return str(value)
        
        # Remove potentially dangerous characters
        value = re.sub(r'[<>\"\'%;()&+]', '', value)
        
        # Type-specific sanitization
        if input_type == 'username':
            # Allow only alphanumeric, hyphens, and underscores
            value = re.sub(r'[^a-zA-Z0-9-_]', '', value)
            value = value[:39]  # GitHub username limit
            
        elif input_type == 'repository':
            # Allow alphanumeric, hyphens, underscores, and dots
            value = re.sub(r'[^a-zA-Z0-9-_.]', '', value)
            value = value[:100]  # Reasonable limit
            
        elif input_type == 'email':
            # Basic email validation
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, value):
                raise ValueError("Invalid email format")
                
        return value.strip()
    
    def validate_api_key(self, api_key: str) -> bool:
        """Validate API key format"""
        if not api_key:
            return False
            
        # Basic API key validation (alphanumeric with hyphens)
        api_key_pattern = r'^[a-zA-Z0-9-]{20,}$'
        return bool(re.match(api_key_pattern, api_key))
    
    def log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Log security events"""
        logger.warning(f"Security event: {event_type}", extra=details)
        
        if self.redis_client:
            try:
                key = f"security_events:{event_type}"
                event = {
                    'timestamp': time.time(),
                    'ip': request.remote_addr,
                    'user_agent': request.headers.get('User-Agent', ''),
                    'details': details
                }
                self.redis_client.lpush(key, str(event))
                self.redis_client.ltrim(key, 0, 999)  # Keep last 1000 events
            except Exception as e:
                logger.error(f"Failed to log security event: {e}")

class InputValidator:
    def __init__(self):
        self.patterns = {
            'username': r'^[a-zA-Z0-9]([a-zA-Z0-9-_]){0,38}$',
            'repository': r'^[a-zA-Z0-9_.-]+$',
            'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
            'url': r'^https?://.+$',
            'github_token': r'^ghp_[a-zA-Z0-9]{36}$|^github_pat_[a-zA-Z0-9]{22}_[a-zA-Z0-9]{59}$'
        }
    
    def validate(self, value: str, pattern_name: str) -> bool:
        """Validate input against pattern"""
        pattern = self.patterns.get(pattern_name)
        if not pattern:
            return False
        return bool(re.match(pattern, value))
    
    def validate_github_username(self, username: str) -> bool:
        """Validate GitHub username"""
        return self.validate(username, 'username')
    
    def validate_repository_name(self, repo: str) -> bool:
        """Validate repository name"""
        return self.validate(repo, 'repository')

class CSRFProtector:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.token_expiry = 3600  # 1 hour
        
    def generate_csrf_token(self, user_id: str) -> str:
        """Generate CSRF token"""
        import secrets
        token = secrets.token_urlsafe(32)
        
        if self.redis_client:
            key = f"csrf_token:{user_id}:{token}"
            self.redis_client.setex(key, self.token_expiry, '1')
            
        return token
    
    def validate_csrf_token(self, user_id: str, token: str) -> bool:
        """Validate CSRF token"""
        if not self.redis_client:
            return True
            
        key = f"csrf_token:{user_id}:{token}"
        exists = self.redis_client.exists(key)
        
        if exists:
            self.redis_client.delete(key)  # Single-use token
            
        return bool(exists)

# Security decorators
def require_api_key(security_middleware: SecurityMiddleware):
    """Decorator for requiring API key authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
            
            if not api_key:
                security_middleware.log_security_event('missing_api_key', {
                    'endpoint': request.endpoint,
                    'method': request.method
                })
                return jsonify({'error': 'API key required'}), 401
                
            if not security_middleware.validate_api_key(api_key):
                security_middleware.log_security_event('invalid_api_key', {
                    'api_key': api_key[:8] + '...',  # Log partial key
                    'endpoint': request.endpoint
                })
                return jsonify({'error': 'Invalid API key'}), 401
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def rate_limit(security_middleware: SecurityMiddleware, identifier_func=None):
    """Decorator for rate limiting"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            identifier = identifier_func(request) if identifier_func else request.remote_addr
            
            if not security_middleware.rate_limit_check(identifier):
                security_middleware.log_security_event('rate_limit_exceeded', {
                    'identifier': identifier,
                    'endpoint': request.endpoint
                })
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'retry_after': security_middleware.rate_limit_window
                }), 429
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
