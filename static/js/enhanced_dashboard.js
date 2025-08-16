/**
 * Enhanced DevOps Dashboard JavaScript
 * Comprehensive error handling, validation, and user experience improvements
 */

class DashboardManager {
    constructor() {
        this.currentUsername = '';
        this.currentRepo = '';
        this.charts = {};
        this.cache = new Map();
        this.rateLimitRemaining = 60;
        this.isLoading = false;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.setupValidation();
        this.checkHealth();
        this.setupOfflineHandling();
    }

    setupEventListeners() {
        // Form submission
        document.getElementById('searchBtn')?.addEventListener('click', () => this.handleSearch());
        
        // Enter key handling
        document.getElementById('username')?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.handleSearch();
        });
        
        document.getElementById('repository')?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.handleSearch();
        });

        // Real-time validation
        document.getElementById('username')?.addEventListener('input', (e) => this.validateUsername(e.target.value));
        document.getElementById('repository')?.addEventListener('input', (e) => this.validateRepository(e.target.value));

        // Clear results
        document.getElementById('clearBtn')?.addEventListener('click', () => this.clearResults());

        // Refresh data
        document.getElementById('refreshBtn')?.addEventListener('click', () => this.refreshData());
    }

    setupValidation() {
        // Username validation rules
        this.usernameRegex = /^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$/;
        this.usernameMaxLength = 39;

        // Repository validation rules
        this.repoRegex = /^[a-zA-Z0-9_.-]+$/;
        this.repoMaxLength = 100;
    }

    validateUsername(username) {
        const errorDiv = document.getElementById('usernameError');
        if (!username) {
            this.showFieldError('usernameError', 'Username is required');
            return false;
        }
        
        if (username.length > this.usernameMaxLength) {
            this.showFieldError('usernameError', `Username must be ${this.usernameMaxLength} characters or less`);
            return false;
        }
        
        if (!this.usernameRegex.test(username)) {
            this.showFieldError('usernameError', 'Invalid username format');
            return false;
        }
        
        this.clearFieldError('usernameError');
        return true;
    }

    validateRepository(repo) {
        if (!repo) return true; // Optional field
        
        const errorDiv = document.getElementById('repositoryError');
        if (repo.length > this.repoMaxLength) {
            this.showFieldError('repositoryError', `Repository name must be ${this.repoMaxLength} characters or less`);
            return false;
        }
        
        if (!this.repoRegex.test(repo)) {
            this.showFieldError('repositoryError', 'Invalid repository name format');
            return false;
        }
        
        this.clearFieldError('repositoryError');
        return true;
    }

    showFieldError(fieldId, message) {
        const errorDiv = document.getElementById(fieldId);
        if (errorDiv) {
            errorDiv.textContent = message;
            errorDiv.style.display = 'block';
            errorDiv.className = 'invalid-feedback d-block';
        }
    }

    clearFieldError(fieldId) {
        const errorDiv = document.getElementById(fieldId);
        if (errorDiv) {
            errorDiv.style.display = 'none';
            errorDiv.textContent = '';
        }
    }

    async checkHealth() {
        try {
            const response = await fetch('/api/health');
            const data = await response.json();
            
            if (!data.github_token_configured) {
                this.showAlert('GitHub token not configured. Please check your .env file.', 'warning');
            }
            
            if (!data.redis_connected) {
                console.warn('Redis not connected - caching disabled');
            }
            
            this.updateSystemStatus(data);
        } catch (error) {
            console.error('Health check failed:', error);
            this.showAlert('Unable to connect to server', 'danger');
        }
    }

    updateSystemStatus(data) {
        const statusIndicator = document.getElementById('systemStatus');
        if (statusIndicator) {
            statusIndicator.className = `badge ${data.status === 'healthy' ? 'bg-success' : 'bg-danger'}`;
            statusIndicator.textContent = data.status;
        }
    }

    async handleSearch() {
        const username = document.getElementById('username')?.value?.trim();
        const repository = document.getElementById('repository')?.value?.trim();

        // Validate inputs
        if (!this.validateUsername(username)) {
            return;
        }

        if (repository && !this.validateRepository(repository)) {
            return;
        }

        // Check cache first
        const cacheKey = `${username}:${repository || 'all'}`;
        if (this.cache.has(cacheKey)) {
            const cached = this.cache.get(cacheKey);
            if (Date.now() - cached.timestamp < 300000) { // 5 minutes
                this.displayData(cached.data);
                return;
            }
        }

        await this.loadRepositoryData(username, repository);
    }

    async loadRepositoryData(username, repository) {
        if (this.isLoading) return;

        this.isLoading = true;
        this.showLoading(true);
        this.hideError();

        try {
            if (repository) {
                await this.loadSpecificRepository(username, repository);
            } else {
                await this.loadUserRepositories(username);
            }
        } catch (error) {
            this.handleError(error);
        } finally {
            this.isLoading = false;
            this.showLoading(false);
        }
    }

    async loadUserRepositories(username) {
        const response = await fetch(`/api/repositories/${username}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const repositories = await response.json();
        
        if (repositories.length === 0) {
            throw new Error('No repositories found for this user');
        }
        
        const aggregated = this.aggregateRepositories(repositories);
        this.displayAggregatedData(aggregated);
        
        // Cache the result
        this.cache.set(`${username}:all`, {
            data: aggregated,
            timestamp: Date.now()
        });
    }

    async loadSpecificRepository(username, repository) {
        const response = await fetch(`/api/repository/${username}/${repository}`);
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Repository not found');
        }
        
        const repoData = await response.json();
        this.displayRepositoryData(repoData);
        
        // Cache the result
        this.cache.set(`${username}:${repository}`, {
            data: repoData,
            timestamp: Date.now()
        });
    }

    aggregateRepositories(repositories) {
        const stats = {
            totalStars: 0,
            totalForks: 0,
            totalIssues: 0,
            totalSize: 0,
            languageStats: {},
            repositories: repositories.length,
            topRepositories: []
        };

        repositories.forEach(repo => {
            stats.totalStars += repo.stargazers_count || 0;
            stats.totalForks += repo.forks_count || 0;
            stats.totalIssues += repo.open_issues_count || 0;
            stats.totalSize += repo.size || 0;

            if (repo.language) {
                stats.languageStats[repo.language] = (stats.languageStats[repo.language] || 0) + 1;
            }

            stats.topRepositories.push({
                name: repo.name,
                stars: repo.stargazers_count || 0,
                forks: repo.forks_count || 0,
                issues: repo.open_issues_count || 0,
                language: repo.language || 'N/A',
                url: repo.html_url
            });
        });

        // Sort top repositories by stars
        stats.topRepositories.sort((a, b) => b.stars - a.stars);
        stats.topRepositories = stats.topRepositories.slice(0, 5);

        return stats;
    }

    displayAggregatedData(data) {
        document.getElementById('statsSection').style.display = 'block';
        
        // Update stats cards with animation
        this.animateValue('totalStars', 0, data.totalStars, 1000);
        this.animateValue('totalForks', 0, data.totalForks, 1000);
        this.animateValue('totalIssues', 0, data.totalIssues, 1000);
        this.animateValue('repoSize', 0, data.totalSize, 1000);

        // Create language chart
        this.createLanguageChart(data.languageStats);
        
        // Display top repositories
        this.displayTopRepositories(data.topRepositories);
    }

    displayRepositoryData(repo) {
        document.getElementById('statsSection').style.display = 'block';
        
        // Update stats cards
        this.animateValue('totalStars', 0, repo.stars, 1000);
        this.animateValue('totalForks', 0, repo.forks, 1000);
        this.animateValue('totalIssues', 0, repo.open_issues, 1000);
        this.animateValue('repoSize', 0, repo.size, 1000);

        // Create charts
        this.createLanguageChart(repo.languages || {});
        this.createActivityChart(repo);
        
        // Display repository details
        this.displayRepositoryDetails(repo);
        
        // Display contributors
        this.displayContributors(repo.contributors || []);
    }

    createLanguageChart(languageStats) {
        const ctx = document.getElementById('languageChart');
        if (!ctx) return;

        const labels = Object.keys(languageStats);
        const data = Object.values(languageStats);

        if (this.charts.languageChart) {
            this.charts.languageChart.destroy();
        }

        if (labels.length === 0) {
            ctx.parentElement.innerHTML = '<p class="text-center text-muted">No language data available</p>';
            return;
        }

        this.charts.languageChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: this.generateColors(labels.length),
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                const label = context.label || '';
                                const value = context.parsed;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((value / total) * 100).toFixed(1);
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    createActivityChart(repo) {
        const ctx = document.getElementById('activityChart');
        if (!ctx) return;

        if (this.charts.activityChart) {
            this.charts.activityChart.destroy();
        }

        this.charts.activityChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Stars', 'Forks', 'Open Issues', 'Watchers'],
                datasets: [{
                    label: 'Repository Activity',
                    data: [repo.stars, repo.forks, repo.open_issues, repo.watchers || 0],
                    backgroundColor: ['#f1c40f', '#2ecc71', '#e74c3c', '#3498db'],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }

    displayRepositoryDetails(repo) {
        const detailsDiv = document.getElementById('repositoryDetails');
        if (!detailsDiv) return;

        detailsDiv.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <h6>Repository Information</h6>
                    <p><strong>Name:</strong> <a href="${repo.url}" target="_blank">${repo.name}</a></p>
                    <p><strong>Description:</strong> ${repo.description || 'No description available'}</p>
                    <p><strong>Primary Language:</strong> ${repo.language || 'Not specified'}</p>
                    <p><strong>Created:</strong> ${new Date(repo.created_at).toLocaleDateString()}</p>
                </div>
                <div class="col-md-6">
                    <h6>Activity Timeline</h6>
                    <p><strong>Last Updated:</strong> ${new Date(repo.updated_at).toLocaleDateString()}</p>
                    <p><strong>Last Push:</strong> ${new Date(repo.pushed_at).toLocaleDateString()}</p>
                    <p><strong>Repository Size:</strong> ${repo.size} KB</p>
                    <p><strong>GitHub URL:</strong> <a href="${repo.url}" target="_blank">${repo.url}</a></p>
                </div>
            </div>
        `;
    }

    displayContributors(contributors) {
        const tbody = document.getElementById('contributorsTableBody');
        if (!tbody) return;

        tbody.innerHTML = '';
        
        if (contributors.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center">No contributors found</td></tr>';
            return;
        }

        contributors.forEach(contributor => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <img src="${contributor.avatar_url}" alt="${contributor.login}" 
                         class="rounded-circle" width="30" height="30">
                </td>
                <td>${contributor.login}</td>
                <td>${contributor.contributions}</td>
                <td>
                    <a href="${contributor.html_url}" target="_blank" class="btn btn-sm btn-outline-primary">
                        <i class="fab fa-github"></i> Profile
                    </a>
                </td>
            `;
            tbody.appendChild(row);
        });
    }

    displayTopRepositories(repositories) {
        const container = document.getElementById('topRepositories');
        if (!container) return;

        container.innerHTML = '<h6>Top Repositories</h6>';
        
        repositories.forEach(repo => {
            const repoCard = document.createElement('div');
            repoCard.className = 'card mb-2';
            repoCard.innerHTML = `
                <div class="card-body">
                    <h6 class="card-title">${repo.name}</h6>
                    <div class="d-flex justify-content-between">
                        <span><i class="fas fa-star"></i> ${repo.stars}</span>
                        <span><i class="fas fa-code-branch"></i> ${repo.forks}</span>
                        <span><i class="fas fa-exclamation-circle"></i> ${repo.issues}</span>
                    </div>
                    <a href="${repo.url}" target="_blank" class="btn btn-sm btn-outline-primary mt-2">
                        View Repository
                    </a>
                </div>
            `;
            container.appendChild(repoCard);
        });
    }

    animateValue(elementId, start, end, duration) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const range = end - start;
        const increment = range / (duration / 16);
        let current = start;

        const timer = setInterval(() => {
            current += increment;
            if ((increment > 0 && current >= end) || (increment < 0 && current <= end)) {
                element.textContent = end.toLocaleString();
                clearInterval(timer);
            } else {
                element.textContent = Math.floor(current).toLocaleString();
            }
        }, 16);
    }

    generateColors(count) {
        const colors = [
            '#3498db', '#e74c3c', '#2ecc71', '#9b59b6', '#f1c40f',
            '#e67e22', '#1abc9c', '#34495e', '#7f8c8d', '#d35400',
            '#27ae60', '#8e44ad', '#c0392b', '#16a085', '#2980b9'
        ];
        
        const result = [];
        for (let i = 0; i < count; i++) {
            result.push(colors[i % colors.length]);
        }
        return result;
    }

    showAlert(message, type = 'info') {
        const alertContainer = document.getElementById('alertContainer');
        if (!alertContainer) return;

        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        alertContainer.appendChild(alert);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            alert.remove();
        }, 5000);
    }

    showLoading(show) {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) {
            spinner.style.display = show ? 'block' : 'none';
        }
    }

    showError(message) {
        this.showAlert(message, 'danger');
    }

    hideError() {
        const alertContainer = document.getElementById('alertContainer');
        if (alertContainer) {
            alertContainer.innerHTML = '';
        }
    }

    clearResults() {
        this.hideError();
        document.getElementById('statsSection').style.display = 'none';
        document.getElementById('username').value = '';
        document.getElementById('repository').value = '';
        
        // Clear charts
        Object.values(this.charts).forEach(chart => {
            if (chart) chart.destroy();
        });
        this.charts = {};
        
        // Clear cache
        this.cache.clear();
    }

    refreshData() {
        const username = document.getElementById('username')?.value?.trim();
        const repository = document.getElementById('repository')?.value?.trim();
        
        if (username) {
            this.loadRepositoryData(username, repository);
        }
    }

    setupOfflineHandling() {
        window.addEventListener('online', () => {
            this.showAlert('Connection restored', 'success');
        });

        window.addEventListener('offline', () => {
            this.showAlert('You are offline. Some features may not work.', 'warning');
        });
    }

    handleError(error) {
        console.error('Error:', error);
        
        let message = 'An error occurred while loading data.';
        
        if (error.message.includes('404')) {
            message = 'Repository or user not found.';
        } else if (error.message.includes('403')) {
            message = 'API rate limit exceeded. Please try again later.';
        } else if (error.message.includes('Network')) {
            message = 'Network error. Please check your connection.';
        } else {
            message = error.message || message;
        }
        
        this.showError(message);
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new DashboardManager();
});

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = DashboardManager;
}
