import re
from typing import Dict, Any, Optional

class ValidationError(Exception):
    """Custom validation exception"""
    pass

class GitHubValidator:
    """Validation utilities for GitHub operations"""
    
    @staticmethod
    def validate_username(username: str) -> bool:
        """Validate GitHub username format"""
        if not username or not isinstance(username, str):
            raise ValidationError("Username must be a non-empty string")
        
        # GitHub username rules: alphanumeric and hyphens, max 39 chars
        pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$'
        if not re.match(pattern, username):
            raise ValidationError("Invalid GitHub username format")
        
        return True
    
    @staticmethod
    def validate_repository_name(repo_name: str) -> bool:
        """Validate repository name format"""
        if not repo_name or not isinstance(repo_name, str):
            raise ValidationError("Repository name must be a non-empty string")
        
        # GitHub repository name rules
        pattern = r'^[a-zA-Z0-9_.-]+$'
        if not re.match(pattern, repo_name):
            raise ValidationError("Invalid repository name format")
        
        return True
    
    @staticmethod
    def validate_api_response(response: Dict[str, Any]) -> bool:
        """Validate API response structure"""
        if not isinstance(response, dict):
            raise ValidationError("Invalid API response format")
        
        # Check for required fields
        required_fields = ['status', 'data']
        for field in required_fields:
            if field not in response:
                raise ValidationError(f"Missing required field: {field}")
        
        return True

class InputValidator:
    """Frontend input validation utilities"""
    
    @staticmethod
    def sanitize_input(input_str: str) -> str:
        """Sanitize user input to prevent XSS"""
        if not isinstance(input_str, str):
            return ""
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>\"\'&]', '', input_str)
        return sanitized.strip()
    
    @staticmethod
    def validate_search_query(query: str) -> str:
        """Validate and sanitize search query"""
        if not query or not isinstance(query, str):
            raise ValidationError("Search query must be a non-empty string")
        
        sanitized = InputValidator.sanitize_input(query)
        if len(sanitized) < 1 or len(sanitized) > 100:
            raise ValidationError("Search query must be between 1 and 100 characters")
        
        return sanitized
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        if not email or not isinstance(email, str):
            raise ValidationError("Email must be a non-empty string")
        
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            raise ValidationError("Invalid email format")
        
        return True

class RateLimiter:
    """Rate limiting utilities"""
    
    @staticmethod
    def validate_rate_limit(requests_per_minute: int) -> bool:
        """Validate rate limit configuration"""
        if not isinstance(requests_per_minute, int) or requests_per_minute < 1:
            raise ValidationError("Rate limit must be a positive integer")
        
        if requests_per_minute > 1000:
            raise ValidationError("Rate limit too high")
        
        return True
