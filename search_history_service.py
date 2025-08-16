import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any
import redis
from dotenv import load_dotenv

load_dotenv()

class SearchHistoryService:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.max_history_items = 50
        self.max_favorites = 100
        
    def add_search(self, user_id: str, search_type: str, query: str, metadata: Dict[str, Any] = None) -> bool:
        """Add a search to user's history"""
        search_entry = {
            'type': search_type,
            'query': query,
            'metadata': metadata or {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if self.redis_client:
            key = f"search_history:{user_id}"
            try:
                # Add to beginning of list
                self.redis_client.lpush(key, json.dumps(search_entry))
                # Trim to max items
                self.redis_client.ltrim(key, 0, self.max_history_items - 1)
                # Set expiration (30 days)
                self.redis_client.expire(key, 30 * 24 * 3600)
                return True
            except Exception as e:
                print(f"Error adding search to Redis: {e}")
                return False
        return False
    
    def get_search_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get user's search history"""
        if self.redis_client:
            key = f"search_history:{user_id}"
            try:
                items = self.redis_client.lrange(key, 0, limit - 1)
                return [json.loads(item) for item in items]
            except Exception as e:
                print(f"Error getting search history: {e}")
                return []
        return []
    
    def clear_search_history(self, user_id: str) -> bool:
        """Clear user's search history"""
        if self.redis_client:
            key = f"search_history:{user_id}"
            try:
                self.redis_client.delete(key)
                return True
            except Exception as e:
                print(f"Error clearing search history: {e}")
                return False
        return False
    
    def add_favorite(self, user_id: str, repo_owner: str, repo_name: str, repo_data: Dict[str, Any] = None, overwrite: bool = False) -> bool:
        """Add a repository to user's favorites"""
        favorite_entry = {
            'owner': repo_owner,
            'repo': repo_name,
            'data': repo_data or {},
            'added_at': datetime.utcnow().isoformat()
        }
        
        if self.redis_client:
            key = f"favorites:{user_id}"
            try:
                # Check if already exists
                existing = self.get_favorites(user_id)
                for fav in existing:
                    if fav['owner'] == repo_owner and fav['repo'] == repo_name:
                        return False  # Already exists
                
                # Add to favorites
                self.redis_client.sadd(key, json.dumps(favorite_entry))
                return True
            except Exception as e:
                print(f"Error adding favorite: {e}")
                return False
        return False
    
    def remove_favorite(self, user_id: str, repo_owner: str, repo_name: str) -> bool:
        """Remove a repository from user's favorites"""
        if self.redis_client:
            key = f"favorites:{user_id}"
            try:
                favorites = self.get_favorites(user_id)
                for fav in favorites:
                    if fav['owner'] == repo_owner and fav['repo'] == repo_name:
                        self.redis_client.srem(key, json.dumps(fav))
                        return True
                return False
            except Exception as e:
                print(f"Error removing favorite: {e}")
                return False
        return False
    
    def get_favorites(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's favorites"""
        if self.redis_client:
            key = f"favorites:{user_id}"
            try:
                items = self.redis_client.smembers(key)
                return [json.loads(item) for item in items]
            except Exception as e:
                print(f"Error getting favorites: {e}")
                return []
        return []
    
    def is_favorite(self, user_id: str, repo_owner: str, repo_name: str) -> bool:
        """Check if a repository is in user's favorites"""
        favorites = self.get_favorites(user_id)
        return any(fav['owner'] == repo_owner and fav['repo'] == repo_name for fav in favorites)
    
    def get_search_analytics(self, user_id: str) -> Dict[str, Any]:
        """Get analytics about user's search patterns"""
        history = self.get_search_history(user_id, limit=100)
        
        if not history:
            return {}
        
        # Analyze search patterns
        search_types = {}
        queries = []
        time_distribution = {}
        
        for entry in history:
            # Search type distribution
            search_type = entry.get('type', 'unknown')
            search_types[search_type] = search_types.get(search_type, 0) + 1
            
            # Query analysis
            query = entry.get('query', '')
            if query:
                queries.append(query.lower())
            
            # Time distribution
            timestamp = entry.get('timestamp')
            if timestamp:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                hour = dt.hour
                time_distribution[hour] = time_distribution.get(hour, 0) + 1
        
        # Most common queries
        from collections import Counter
        query_counter = Counter(queries)
        top_queries = query_counter.most_common(5)
        
        return {
            'total_searches': len(history),
            'search_types': search_types,
            'top_queries': top_queries,
            'time_distribution': time_distribution,
            'last_search': history[0] if history else None
        }
    
    def export_search_history(self, user_id: str, format: str = 'json') -> str:
        """Export search history in specified format"""
        history = self.get_search_history(user_id)
        
        if format.lower() == 'json':
            return json.dumps(history, indent=2)
        elif format.lower() == 'csv':
            import csv
            import io
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Type', 'Query', 'Timestamp', 'Metadata'])
            for entry in history:
                writer.writerow([
                    entry.get('type', ''),
                    entry.get('query', ''),
                    entry.get('timestamp', ''),
                    json.dumps(entry.get('metadata', {}))
                ])
            return output.getvalue()
        
        return json.dumps(history, indent=2)
    
    def export_favorites(self, user_id: str, format: str = 'json') -> str:
        """Export favorites in specified format"""
        favorites = self.get_favorites(user_id)
        
        if format.lower() == 'json':
            return json.dumps(favorites, indent=2)
        elif format.lower() == 'csv':
            import csv
            import io
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Owner', 'Repository', 'Added At', 'Data'])
            for fav in favorites:
                writer.writerow([
                    fav.get('owner', ''),
                    fav.get('repo', ''),
                    fav.get('added_at', ''),
                    json.dumps(fav.get('data', {}))
                ])
            return output.getvalue()
        
        return json.dumps(favorites, indent=2)
