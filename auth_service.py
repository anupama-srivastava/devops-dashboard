"""
Authentication Service for DevOps Dashboard
Provides user authentication, authorization, and session management
"""

import jwt
import bcrypt
from datetime import datetime, timedelta
import redis
import json
import uuid
from functools import wraps
from flask import request, jsonify, session
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, redis_client=None, secret_key=None):
        self.redis_client = redis_client
        self.secret_key = secret_key or "devops-dashboard-secret"
        self.token_expiry = 3600  # 1 hour
        self.refresh_token_expiry = 86400  # 24 hours
        
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_tokens(self, user_id: str, username: str, role: str = 'user') -> dict:
        """Generate access and refresh tokens"""
        now = datetime.utcnow()
        
        # Access token
        access_payload = {
            'user_id': user_id,
            'username': username,
            'role': role,
            'exp': now + timedelta(seconds=self.token_expiry),
            'iat': now,
            'type': 'access'
        }
        
        access_token = jwt.encode(access_payload, self.secret_key, algorithm='HS256')
        
        # Refresh token
        refresh_payload = {
            'user_id': user_id,
            'exp': now + timedelta(seconds=self.refresh_token_expiry),
            'iat': now,
            'type': 'refresh'
        }
        
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm='HS256')
        
        # Store refresh token in Redis
        if self.redis_client:
            self.redis_client.setex(
                f"refresh_token:{user_id}",
                self.refresh_token_expiry,
                refresh_token
            )
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'expires_in': self.token_expiry
        }
    
    def verify_token(self, token: str) -> dict:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return {'error': 'Token expired'}
        except jwt.InvalidTokenError:
            return {'error': 'Invalid token'}
    
    def refresh_access_token(self, refresh_token: str) -> dict:
        """Refresh access token using refresh token"""
        try:
            payload = jwt.decode(refresh_token, self.secret_key, algorithms=['HS256'])
            
            if payload.get('type') != 'refresh':
                return {'error': 'Invalid token type'}
            
            user_id = payload.get('user_id')
            
            # Verify refresh token exists in Redis
            if self.redis_client:
                stored_token = self.redis_client.get(f"refresh_token:{user_id}")
                if not stored_token or stored_token.decode('utf-8') != refresh_token:
                    return {'error': 'Invalid refresh token'}
            
            # Generate new tokens
            user_data = self.get_user_data(user_id)
            if not user_data:
                return {'error': 'User not found'}
                
            return self.generate_tokens(user_id, user_data['username'], user_data.get('role', 'user'))
            
        except jwt.ExpiredSignatureError:
            return {'error': 'Refresh token expired'}
        except jwt.InvalidTokenError:
            return {'error': 'Invalid refresh token'}
    
    def store_user_data(self, user_data: dict) -> bool:
        """Store user data in Redis"""
        if self.redis_client:
            try:
                user_id = user_data.get('user_id', str(uuid.uuid4()))
                self.redis_client.hset(
                    f"user:{user_id}",
                    mapping=user_data
                )
                return True
            except Exception as e:
                logger.error(f"Failed to store user data: {e}")
        return False
    
    def get_user_data(self, user_id: str) -> dict:
        """Get user data from Redis"""
        if self.redis_client:
            try:
                user_data = self.redis_client.hgetall(f"user:{user_id}")
                return {k.decode('utf-8'): v.decode('utf-8') for k, v in user_data.items()}
            except Exception as e:
                logger.error(f"Failed to get user data: {e}")
        return {}
    
    def revoke_token(self, user_id: str) -> bool:
        """Revoke refresh token"""
        if self.redis_client:
            try:
                self.redis_client.delete(f"refresh_token:{user_id}")
                return True
            except Exception as e:
                logger.error(f"Failed to revoke token: {e}")
        return False
    
    def require_auth(self, required_role: str = None):
        """Decorator for requiring authentication"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                token = None
                
                # Check for token in Authorization header
                auth_header = request.headers.get('Authorization')
                if auth_header and auth_header.startswith('Bearer '):
                    token = auth_header.split(' ')[1]
                
                # Check for token in session
                if not token and 'access_token' in session:
                    token = session['access_token']
                
                if not token:
                    return jsonify({'error': 'No token provided'}), 401
                
                payload = self.verify_token(token)
                if 'error' in payload:
                    return jsonify(payload), 401
                
                # Check role if required
                if required_role and payload.get('role') != required_role:
                    return jsonify({'error': 'Insufficient permissions'}), 403
                
                # Add user info to request context
                request.current_user = payload
                return f(*args, **kwargs)
                
            return decorated_function
        return decorator
    
    def create_default_admin(self):
        """Create default admin user"""
        admin_data = {
            'user_id': 'admin-001',
            'username': 'admin',
            'email': 'admin@devops-dashboard.local',
            'password': self.hash_password('admin123'),
            'role': 'admin',
            'created_at': datetime.utcnow().isoformat(),
            'is_active': 'true'
        }
        
        return self.store_user_data(admin_data)

class RoleManager:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service
        self.roles = {
            'admin': {
                'permissions': ['read', 'write', 'delete', 'manage_users', 'manage_system'],
                'description': 'Full system access'
            },
            'user': {
                'permissions': ['read', 'write'],
                'description': 'Standard user access'
            },
            'viewer': {
                'permissions': ['read'],
                'description': 'Read-only access'
            }
        }
    
    def has_permission(self, user_role: str, permission: str) -> bool:
        """Check if user role has specific permission"""
        role_data = self.roles.get(user_role, {})
        return permission in role_data.get('permissions', [])
    
    def get_user_permissions(self, user_role: str) -> list:
        """Get all permissions for a user role"""
        role_data = self.roles.get(user_role, {})
        return role_data.get('permissions', [])
