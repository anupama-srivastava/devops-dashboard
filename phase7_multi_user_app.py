"""
Phase 7: Multi-user Support & Security Implementation
Enhanced DevOps Dashboard with full multi-user support, authentication, and security features
"""

from flask import Flask, render_template, jsonify, request, session, redirect, url_for, flash
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
import redis
import jwt
import uuid
import os
from datetime import datetime, timedelta
import logging
from functools import wraps
import re
from typing import Dict, Any, Optional

# Import existing services
from auth_service import AuthService, RoleManager
from security_middleware import SecurityMiddleware, InputValidator, CSRFProtector
from notification_service import NotificationService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'devops-dashboard-secret-key-change-in-production')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-string-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)

# Initialize extensions
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")
jwt_manager = JWTManager(app)

# Initialize services
auth_service = AuthService(redis_client=None, secret_key=app.config['SECRET_KEY'])
security_middleware = SecurityMiddleware(redis_client=None)
notification_service = NotificationService()
role_manager = RoleManager(auth_service)
csrf_protector = CSRFProtector(redis_client=None)
input_validator = InputValidator()

# User management system
class UserManager:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service
        self.users = {}  # In-memory storage (use database in production)
        self.sessions = {}
        
    def create_user(self, username: str, email: str, password: str, role: str = 'user') -> Dict[str, Any]:
        """Create a new user"""
        if username in self.users:
            return {'error': 'Username already exists'}
            
        if not input_validator.validate(username, 'username'):
            return {'error': 'Invalid username format'}
            
        if not input_validator.validate(email, 'email'):
            return {'error': 'Invalid email format'}
            
        user_id = str(uuid.uuid4())
        hashed_password = auth_service.hash_password(password)
        
        user_data = {
            'user_id': user_id,
            'username': username,
            'email': email,
            'password': hashed_password,
            'role': role,
            'created_at': datetime.utcnow().isoformat(),
            'last_login': None,
            'is_active': True,
            'preferences': {
                'theme': 'light',
                'notifications': True,
                'auto_refresh': False
            }
        }
        
        self.users[username] = user_data
        self.auth_service.store_user_data(user_data)
        
        # Send welcome notification
        notification_service.send_notification(
            user_id,
            'Welcome to DevOps Dashboard!',
            f'Your account has been created successfully. Role: {role}'
        )
        
        return {'success': True, 'user_id': user_id, 'username': username}
    
    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user and return tokens"""
        user = self.users.get(username)
        if not user:
            return {'error': 'User not found'}
            
        if not user.get('is_active', True):
            return {'error': 'Account disabled'}
            
        if not auth_service.verify_password(password, user['password']):
            return {'error': 'Invalid credentials'}
            
        # Update last login
        user['last_login'] = datetime.utcnow().isoformat()
        
        # Generate tokens
        tokens = auth_service.generate_tokens(
            user['user_id'], 
            user['username'], 
            user['role']
        )
        
        # Create session
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            'user_id': user['user_id'],
            'username': username,
            'role': user['role'],
            'created_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(hours=1)).isoformat()
        }
        
        return {
            'success': True,
            'tokens': tokens,
            'user': {
                'user_id': user['user_id'],
                'username': username,
                'email': user['email'],
                'role': user['role']
            },
            'session_id': session_id
        }
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        for username, user in self.users.items():
            if user['user_id'] == user_id:
                return user
        return None
    
    def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
            
        user['preferences'].update(preferences)
        return True
    
    def deactivate_user(self, user_id: str) -> bool:
        """Deactivate user account"""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
            
        user['is_active'] = False
        return True
    
    def get_all_users(self) -> list:
        """Get all users (admin only)"""
        return [
            {
                'user_id': user['user_id'],
                'username': user['username'],
                'email': user['email'],
                'role': user['role'],
                'created_at': user['created_at'],
                'last_login': user['last_login'],
                'is_active': user['is_active']
            }
            for user in self.users.values()
        ]

# Initialize user manager
user_manager = UserManager(auth_service)

# Security decorators
def require_auth(roles=None):
    """Decorator for requiring authentication and optional role checking"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = None
            
            # Check for token in Authorization header
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
            
            # Check for token in session
            if not token:
                token = session.get('access_token')
            
            if not token:
                return jsonify({'error': 'No token provided'}), 401
            
            payload = auth_service.verify_token(token)
            if 'error' in payload:
                return jsonify(payload), 401
            
            # Check role if required
            if roles and payload.get('role') not in roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            # Add user info to request context
            request.current_user = payload
            return f(*args, **kwargs)
            
        return decorated_function
    return decorator

# API Routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    required_fields = ['username', 'email', 'password']
    if not all(field in data for field in required_fields):
        return jsonify({'error': 'Missing required fields'}), 400
    
    result = user_manager.create_user(
        data['username'],
        data['email'],
        data['password'],
        data.get('role', 'user')
    )
    
    if 'error' in result:
        return jsonify(result), 400
    
    return jsonify(result), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login"""
    data = request.get_json()
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    result = user_manager.authenticate_user(username, password)
    
    if 'error' in result:
        return jsonify(result), 401
    
    # Store token in session
    session['access_token'] = result['tokens']['access_token']
    session['user_id'] = result['user']['user_id']
    session['username'] = result['user']['username']
    session['role'] = result['user']['role']
    
    return jsonify(result)

@app.route('/api/auth/logout', methods=['POST'])
@require_auth()
def logout():
    """User logout"""
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/auth/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token"""
    refresh_token = request.json.get('refresh_token')
    if not refresh_token:
        return jsonify({'error': 'Refresh token required'}), 400
    
    result = auth_service.refresh_access_token(refresh_token)
    if 'error' in result:
        return jsonify(result), 401
    
    return jsonify(result)

@app.route('/api/auth/profile')
@require_auth()
def get_profile():
    """Get current user profile"""
    user_id = request.current_user['user_id']
    user = user_manager.get_user_by_id(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({
        'user_id': user['user_id'],
        'username': user['username'],
        'email': user['email'],
        'role': user['role'],
        'preferences': user['preferences']
    })

@app.route('/api/auth/profile', methods=['PUT'])
@require_auth()
def update_profile():
    """Update user profile"""
    user_id = request.current_user['user_id']
    data = request.get_json()
    
    if 'preferences' in data:
        user_manager.update_user_preferences(user_id, data['preferences'])
    
    return jsonify({'success': True})

@app.route('/api/admin/users')
@require_auth(roles=['admin'])
def get_all_users():
    """Get all users (admin only)"""
    users = user_manager.get_all_users()
    return jsonify({'users': users})

@app.route('/api/admin/users/<user_id>', methods=['PUT'])
@require_auth(roles=['admin'])
def update_user_role(user_id):
    """Update user role (admin only)"""
    data = request.get_json()
    new_role = data.get('role')
    
    if new_role not in ['admin', 'user', 'viewer']:
        return jsonify({'error': 'Invalid role'}), 400
    
    user = user_manager.get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    user['role'] = new_role
    return jsonify({'success': True})

@app.route('/api/admin/users/<user_id>', methods=['DELETE'])
@require_auth(roles=['admin'])
def delete_user(user_id):
    """Delete user (admin only)"""
    success = user_manager.deactivate_user(user_id)
    if not success:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({'success': True})

# Protected API routes
@app.route('/api/protected/repositories/<username>')
@require_auth()
def get_protected_repositories(username):
    """Get repositories with authentication"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    repositories = github_service.get_repositories(username)
    return jsonify(repositories)

@app.route('/api/protected/repository/<owner>/<repo>')
@require_auth()
def get_protected_repository_details(owner, repo):
    """Get repository details with authentication"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    stats = github_service.get_repository_stats(owner, repo)
    if stats:
        return jsonify(stats)
    else:
        return jsonify({'error': 'Repository not found'}), 404

# Dashboard routes
@app.route('/login')
def login_page():
    """Login page"""
    return render_template('login.html')

@app.route('/register')
def register_page():
    """Registration page"""
    return render_template('register.html')

@app.route('/admin')
@require_auth(roles=['admin'])
def admin_dashboard():
    """Admin dashboard"""
    return render_template('admin_dashboard.html')

@app.route('/dashboard')
@require_auth()
def user_dashboard():
    """User dashboard"""
    return render_template('user_dashboard.html')

# Security headers
@app.after_request
def after_request(response):
    """Add security headers to all responses"""
    return security_middleware.add_security_headers(response)

# Error handlers
@app.errorhandler(401)
def unauthorized(error):
    return jsonify({'error': 'Unauthorized'}), 401

@app.errorhandler(403)
def forbidden(error):
    return jsonify({'error': 'Forbidden'}), 403

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Initialize default admin
def init_default_admin():
    """Create default admin user"""
    admin_result = user_manager.create_user(
        'admin',
        'admin@devops-dashboard.local',
        'admin123',
        'admin'
    )
    
    if admin_result.get('success'):
        print("Default admin created: admin/admin123")
    else:
        print("Admin user already exists or creation failed")

if __name__ == '__main__':
    init_default_admin()
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
