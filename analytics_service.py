from datetime import datetime, timedelta
import json
import redis
import pandas as pd
from typing import Dict, List, Optional, Any
import numpy as np
from collections import defaultdict
import hashlib

class AnalyticsService:
    """Advanced analytics service for repository data tracking and analysis"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.ANALYTICS_PREFIX = "analytics:"
        self.HISTORICAL_PREFIX = "historical:"
        self.TRENDS_PREFIX = "trends:"
        
    def track_repository_metrics(self, owner: str, repo: str, metrics: Dict[str, Any]) -> None:
        """Track repository metrics over time"""
        repo_key = f"{owner}/{repo}"
        timestamp = datetime.utcnow()
        
        # Store historical data
        historical_key = f"{self.HISTORICAL_PREFIX}{repo_key}:{timestamp.strftime('%Y%m%d_%H%M')}"
        historical_data = {
            'timestamp': timestamp.isoformat(),
            'stars': metrics.get('stars', 0),
            'forks': metrics.get('forks', 0),
            'open_issues': metrics.get('open_issues', 0),
            'size': metrics.get('size', 0),
            'watchers': metrics.get('watchers', 0),
            'contributors_count': len(metrics.get('contributors', [])),
            'languages': metrics.get('languages', {}),
            'topics': metrics.get('topics', [])
        }
        
        self.redis.setex(historical_key, 86400 * 30, json.dumps(historical_data))  # 30 days
        
        # Update daily aggregates
        daily_key = f"{self.ANALYTICS_PREFIX}daily:{repo_key}:{timestamp.strftime('%Y%m%d')}"
        daily_data = self.redis.get(daily_key)
        if daily_data:
            daily = json.loads(daily_data)
            daily['snapshots'].append(historical_data)
        else:
            daily = {'snapshots': [historical_data]}
        
        self.redis.setex(daily_key, 86400 * 90, json.dumps(daily))  # 90 days
        
    def get_repository_trends(self, owner: str, repo: str, days: int = 30) -> Dict[str, Any]:
        """Get repository trends over specified days"""
        repo_key = f"{owner}/{repo}"
        trends = {
            'stars_trend': [],
            'forks_trend': [],
            'issues_trend': [],
            'contributors_trend': [],
            'growth_rate': {},
            'predictions': {}
        }
        
        # Collect historical data
        historical_data = []
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=i)
            daily_key = f"{self.ANALYTICS_PREFIX}daily:{repo_key}:{date.strftime('%Y%m%d')}"
            daily_data = self.redis.get(daily_key)
            
            if daily_data:
                daily = json.loads(daily_data)
                if daily['snapshots']:
                    # Use latest snapshot of the day
                    snapshot = daily['snapshots'][-1]
                    historical_data.append({
                        'date': date.isoformat(),
                        **snapshot
                    })
        
        if not historical_data:
            return trends
            
        # Sort by date
        historical_data.sort(key=lambda x: x['date'])
        
        # Calculate trends
        df = pd.DataFrame(historical_data)
        
        # Basic trend analysis
        trends['stars_trend'] = [
            {'date': item['date'], 'value': item['stars']} 
            for item in historical_data
        ]
        trends['forks_trend'] = [
            {'date': item['date'], 'value': item['forks']} 
            for item in historical_data
        ]
        trends['issues_trend'] = [
            {'date': item['date'], 'value': item['open_issues']} 
            for item in historical_data
        ]
        
        # Calculate growth rates
        if len(historical_data) > 1:
            first = historical_data[0]
            last = historical_data[-1]
            
            trends['growth_rate'] = {
                'stars': self._calculate_growth_rate(first['stars'], last['stars']),
                'forks': self._calculate_growth_rate(first['forks'], last['forks']),
                'issues': self._calculate_growth_rate(first['open_issues'], last['open_issues'])
            }
            
            # Simple linear regression for predictions
            trends['predictions'] = self._generate_predictions(historical_data)
        
        return trends
    
    def get_performance_metrics(self, owner: str, repo: str) -> Dict[str, Any]:
        """Get performance metrics for a repository"""
        repo_key = f"{owner}/{repo}"
        
        # Cache hit rates
        cache_stats = self._get_cache_stats(repo_key)
        
        # Response times (simulated - would be tracked in production)
        response_times = self._get_response_time_stats(repo_key)
        
        # API usage patterns
        api_usage = self._get_api_usage_stats(repo_key)
        
        return {
            'cache_hit_rate': cache_stats['hit_rate'],
            'average_response_time': response_times['avg'],
            'api_calls_per_day': api_usage['daily_calls'],
            'data_freshness': self._calculate_data_freshness(repo_key),
            'last_updated': datetime.utcnow().isoformat()
        }
    
    def get_global_analytics(self) -> Dict[str, Any]:
        """Get global analytics across all tracked repositories"""
        # Get all repository keys
        pattern = f"{self.ANALYTICS_PREFIX}daily:*"
        keys = self.redis.keys(pattern)
        
        total_repos = len(set(key.split(':')[2] for key in keys))
        
        # Calculate global metrics
        global_stats = {
            'total_tracked_repositories': total_repos,
            'total_api_calls': self._get_total_api_calls(),
            'average_cache_hit_rate': self._get_global_cache_hit_rate(),
            'most_popular_repositories': self._get_popular_repositories(),
            'trending_languages': self._get_trending_languages(),
            'last_updated': datetime.utcnow().isoformat()
        }
        
        return global_stats
    
    def generate_analytics_report(self, owner: str, repo: str, days: int = 30) -> Dict[str, Any]:
        """Generate comprehensive analytics report for a repository"""
        trends = self.get_repository_trends(owner, repo, days)
        performance = self.get_performance_metrics(owner, repo)
        
        return {
            'repository': f"{owner}/{repo}",
            'period': f"Last {days} days",
            'trends': trends,
            'performance': performance,
            'insights': self._generate_insights(trends),
            'recommendations': self._generate_recommendations(trends),
            'generated_at': datetime.utcnow().isoformat()
        }
    
    def _calculate_growth_rate(self, old_value: int, new_value: int) -> Dict[str, float]:
        """Calculate growth rate between two values"""
        if old_value == 0:
            return {'percentage': 0.0, 'absolute': new_value}
        
        percentage = ((new_value - old_value) / old_value) * 100
        return {
            'percentage': round(percentage, 2),
            'absolute': new_value - old_value
        }
    
    def _generate_predictions(self, historical_data: List[Dict]) -> Dict[str, Any]:
        """Generate simple predictions based on historical data"""
        if len(historical_data) < 3:
            return {}
        
        # Simple linear regression for next 7 days
        predictions = {}
        
        # Predict stars
        stars_values = [item['stars'] for item in historical_data]
        if len(set(stars_values)) > 1:
            stars_trend = np.polyfit(range(len(stars_values)), stars_values, 1)
            predicted_stars = int(np.polyval(stars_trend, len(stars_values) + 7))
            predictions['stars_7_days'] = max(0, predicted_stars)
        
        # Predict forks
        forks_values = [item['forks'] for item in historical_data]
        if len(set(forks_values)) > 1:
            forks_trend = np.polyfit(range(len(forks_values)), forks_values, 1)
            predicted_forks = int(np.polyval(forks_trend, len(forks_values) + 7))
            predictions['forks_7_days'] = max(0, predicted_forks)
        
        return predictions
    
    def _get_cache_stats(self, repo_key: str) -> Dict[str, float]:
        """Get cache statistics for a repository"""
        # This would track actual cache hits/misses
        return {
            'hit_rate': 85.5,  # Simulated
            'misses': 15,
            'hits': 87
        }
    
    def _get_response_time_stats(self, repo_key: str) -> Dict[str, float]:
        """Get response time statistics"""
        # This would track actual response times
        return {
            'avg': 245.3,  # milliseconds
            '
