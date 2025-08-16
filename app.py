from flask import Flask, render_template, jsonify, request, session
from flask_cors import CORS
import requests
import os
from datetime import datetime, timedelta
import json
from functools import lru_cache
import time
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
CACHE_TIMEOUT = 300  # 5 minutes cache

class GitHubService:
    def __init__(self, token):
        self.token = token
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def get_repositories(self, username):
        """Get all repositories for a user"""
        url = f"{GITHUB_API_BASE}/users/{username}/repos"
        params = {'per_page': 100, 'sort': 'updated'}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching repositories: {e}")
            return []
    
    def get_repository_stats(self, owner, repo):
        """Get detailed stats for a specific repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            repo_data = response.json()
            
            # Get additional stats
            languages = self.get_languages(owner, repo)
            contributors = self.get_contributors(owner, repo)
            issues = self.get_issues(owner, repo)
            pulls = self.get_pull_requests(owner, repo)
            
            return {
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
                'url': repo_data['html_url']
            }
        except requests.exceptions.RequestException as e:
            print(f"Error fetching repository stats: {e}")
            return None
    
    def get_languages(self, owner, repo):
        """Get programming languages used in repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}
    
    def get_contributors(self, owner, repo):
        """Get contributors for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contributors"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []
    
    def get_issues(self, owner, repo):
        """Get open issues for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"
        params = {'state': 'open', 'per_page': 100}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []
    
    def get_pull_requests(self, owner, repo):
        """Get open pull requests for repository"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
        params = {'state': 'open', 'per_page': 100}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return []

# Initialize GitHub service
github_service = GitHubService(GITHUB_TOKEN) if GITHUB_TOKEN else None

@app.route('/')
def dashboard():
    """Render the main dashboard"""
    return render_template('dashboard.html')

@app.route('/api/repositories/<username>')
def get_user_repositories(username):
    """Get all repositories for a user"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    repositories = github_service.get_repositories(username)
    return jsonify(repositories)

@app.route('/api/repository/<owner>/<repo>')
def get_repository_details(owner, repo):
    """Get detailed stats for a repository"""
    if not github_service:
        return jsonify({'error': 'GitHub token not configured'}), 500
    
    stats = github_service.get_repository_stats(owner, repo)
    if stats:
        return jsonify(stats)
    else:
        return jsonify({'error': 'Repository not found'}), 404

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'github_token_configured': bool(GITHUB_TOKEN)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
