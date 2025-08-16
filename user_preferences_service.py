import json
from typing import Dict, Any, Optional
import redis
from datetime import datetime

class UserPreferencesService:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.default_preferences = {
            'theme': 'light',
            'language': 'en',
            'items_per_page': 10,
            'auto_refresh': True,
            'refresh_interval': 30,
            'notifications': {
                'email': False,
                'push': True,
                'desktop': True
            },
            'export_settings': {
                'default_format': 'json',
                'include_metadata': True,
                'include_timestamps': True
            },
            'search_settings': {
                'default_sort': 'stars',
                'default_order': 'desc',
                'auto_save_searches': True,
                'max_history_items': 50
            },
            'display_settings': {
                'show_descriptions': True,
                'show_languages': True,
                'show_stars': True,
                'show_forks': True,
                'compact_view': False
            }
        }
    
    def get_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user preferences"""
        if self.redis_client:
            key = f"preferences:{user_id}"
            try:
                preferences_json = self.redis_client.get(key)
                if preferences_json:
                    user_prefs = json.loads(preferences_json)
                    # Merge with defaults to ensure all keys exist
                    return self._merge_preferences(self.default_preferences, user_prefs)
            except Exception as e:
                print(f"Error getting preferences: {e}")
        
        return self.default_preferences.copy()
    
    def update_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        if self.redis_client:
            key = f"preferences:{user_id}"
            try:
                # Get existing preferences
                current_prefs = self.get_preferences(user_id)
                
                # Merge new preferences with existing ones
                updated_prefs = self._merge_preferences(current_prefs, preferences)
                
                # Save to Redis
                self.redis_client.set(key, json.dumps(updated_prefs))
                return True
            except Exception as e:
                print(f"Error updating preferences: {e}")
                return False
        return False
    
    def reset_preferences(self, user_id: str) -> bool:
        """Reset preferences to defaults"""
        if self.redis_client:
            key = f"preferences:{user_id}"
            try:
                self.redis_client.set(key, json.dumps(self.default_preferences))
                return True
            except Exception as e:
                print(f"Error resetting preferences: {e}")
                return False
        return False
    
    def get_preference(self, user_id: str, key: str) -> Any:
        """Get a specific preference value"""
        preferences = self.get_preferences(user_id)
        keys = key.split('.')
        
        value = preferences
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        
        return value
    
    def set_preference(self, user_id: str, key: str, value: Any) -> bool:
        """Set a specific preference value"""
        keys = key.split('.')
        preferences = self.get_preferences(user_id)
        
        # Navigate to the correct nested dictionary
        current = preferences
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        # Set the value
        current[keys[-1]] = value
        
        return self.update_preferences(user_id, preferences)
    
    def _merge_preferences(self, default: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge user preferences with defaults"""
        result = default.copy()
        
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_preferences(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get complete user profile including preferences and usage stats"""
        preferences = self.get_preferences(user_id)
        
        return {
            'user_id': user_id,
            'preferences': preferences,
            'created_at': self.get_preference(user_id, 'created_at') or datetime.utcnow().isoformat(),
            'last_updated': datetime.utcnow().isoformat()
        }
    
    def export_preferences(self, user_id: str) -> str:
        """Export user preferences as JSON"""
        preferences = self.get_preferences(user_id)
        return json.dumps(preferences, indent=2)
    
    def import_preferences(self, user_id: str, preferences_json: str) -> bool:
        """Import user preferences from JSON"""
        try:
            preferences = json.loads(preferences_json)
            return self.update_preferences(user_id, preferences)
        except json.JSONDecodeError:
            return False
    
    def get_theme_preference(self, user_id: str) -> str:
        """Get user's theme preference"""
        return self.get_preference(user_id, 'theme') or 'light'
    
    def set_theme_preference(self, user_id: str, theme: str) -> bool:
        """Set user's theme preference"""
        return self.set_preference(user_id, 'theme', theme)
    
    def get_notification_preferences(self, user_id: str) -> Dict[str, bool]:
        """Get user's notification preferences"""
        return self.get_preference(user_id, 'notifications') or {}
    
    def set_notification_preference(self, user_id: str, notification_type: str, enabled: bool) -> bool:
        """Set a specific notification preference"""
        notifications = self.get_notification_preferences(user_id)
        notifications[notification_type] = enabled
        return self.set_preference(user_id, 'notifications', notifications)
    
    def get_export_settings(self, user_id: str) -> Dict[str, Any]:
        """Get user's export settings"""
        return self.get_preference(user_id, 'export_settings') or {}
    
    def get_search_settings(self, user_id: str) -> Dict[str, Any]:
        """Get user's search settings"""
        return self.get_preference(user_id, 'search_settings') or {}
    
    def get_display_settings(self, user_id: str) -> Dict[str, Any]:
        """Get user's display settings"""
        return self.get_preference(user_id, 'display_settings') or {}
