import logging
import traceback
from functools import wraps
from flask import jsonify, request
from werkzeug.exceptions import HTTPException
import time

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

class AppError(Exception):
    """Base application error"""
    def __init__(self, message, status_code=400, payload=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload

class ValidationError(AppError):
    """Validation error"""
    def __init__(self, message, payload=None):
        super().__init__(message, 400, payload)

class NotFoundError(AppError):
    """Resource not found error"""
    def __init__(self, message="Resource not found", payload=None):
        super().__init__(message, 404, payload)

class RateLimitError(AppError):
    """Rate limit exceeded error"""
    def __init__(self, message="Rate limit exceeded", payload=None):
        super().__init__(message, 429, payload)

class GitHubAPIError(AppError):
    """GitHub API error"""
    def __init__(self, message="GitHub API error", payload=None):
        super().__init__(message, 502, payload)

def handle_error(error):
    """Global error handler"""
    response = {
        'error': {
            'message': str(error),
            'type': type(error).__name__,
            'timestamp': time.time()
        }
    }
    
    if hasattr(error, 'status_code'):
        status_code = error.status_code
    elif isinstance(error, HTTPException):
        status_code = error.code
    else:
        status_code = 500
    
    response['error']['status_code'] = status_code
    
    if hasattr(error, 'payload') and error.payload:
        response['error']['details'] = error.payload
    
    # Log the error
    logger.error(f"Error {status_code}: {str(error)} - {request.url}")
    if status_code >= 500:
        logger.error(traceback.format_exc())
    
    return jsonify(response), status_code

def validate_json(f):
    """Decorator to validate JSON input"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method in ['POST', 'PUT', 'PATCH']:
            if not request.is_json:
                raise ValidationError("Content-Type must be application/json")
            if not request.get_json():
                raise ValidationError("Request body must contain valid JSON")
        return f(*args, **kwargs)
    return decorated_function

def log_request(f):
    """Decorator to log requests"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = time.time()
        logger.info(f"Request: {request.method} {request.url} - {request.remote_addr}")
        
        response = f(*args, **kwargs)
        
        duration = time.time() - start_time
        logger.info(f"Response: {request.method} {request.url} - {response[1] if isinstance(response, tuple) else 200} - {duration:.2f}s")
        
        return response
    return decorated_function

def rate_limit(max_requests=60, window=60):
    """Rate limiting decorator"""
    def decorator(f):
        request_counts = {}
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr
            current_time = time.time()
            
            # Clean old entries
            request_counts[client_ip] = [
                timestamp for timestamp in request_counts.get(client_ip, [])
                if current_time - timestamp < window
            ]
            
            if len(request_counts.get(client_ip, [])) >= max_requests:
                raise RateLimitError(f"Rate limit exceeded. Max {max_requests} requests per {window} seconds")
            
            request_counts.setdefault(client_ip, []).append(current_time)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
