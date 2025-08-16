/**
 * Advanced DevOps Dashboard JavaScript
 * Real-time GitHub repository analytics with advanced features
 */

class AdvancedDashboard {
    constructor() {
        this.socket = null;
        this.currentUser = null;
        this.repositories = [];
        this.filteredRepositories = [];
        this.currentPage = 1;
        this.perPage = 20;
        this.totalRepos = 0;
        this.username = 'octocat'; // Default username
        this.filters = {};
        this.settings = {
            theme: 'light',
            autoRefresh: false,
            refreshInterval: 30
        };
        
        this.init();
    }

    init() {
        this.setupSocketIO();
        this.setupEventListeners();
        this.loadSettings();
        this.loadDashboard();
        this.setupTheme();
    }

    setupSocketIO() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('Connected to real-time updates');
            this.updateConnectionStatus(true);
        });

        this.socket.on('disconnect', () => {
            console.log('Disconnected from real-time updates');
            this.updateConnectionStatus(false);
        });

        this.socket.on('repository_update', (data) => {
            this.handleRepositoryUpdate(data);
        });
    }

    setupEventListeners() {
        // Search functionality
        document.getElementById('quick-search').addEventListener('input', 
            this.debounce(this.handleSearch.bind(this), 300));

        // Theme toggle
        document.getElementById('theme-toggle').addEventListener('click', this.toggleTheme.bind(this));

        // Filter controls
        document.getElementById('theme-select').addEventListener('change', this.handleThemeChange.bind(this));
        document.getElementById('auto-refresh').addEventListener('change', this.handleAutoRefresh.bind(this));
        document.getElementById('refresh-interval').addEventListener('change', this.handleRefreshInterval.bind(this));

        // Responsive sidebar toggle
        document.querySelector('.navbar-toggler').addEventListener('click', this.toggleSidebar.bind(this));

        // Infinite scroll
        window.addEventListener('scroll', this.debounce(this.handleScroll.bind(this), 100));
    }

    async loadDashboard() {
        try {
            this.showLoading(true);
            await this.loadRepositories();
            await this.loadStats();
            await this.loadCharts();
            this.showLoading(false);
        } catch (error) {
            console.error('Error loading dashboard:', error);
            this.showError('Failed to load dashboard data');
        }
    }

    async loadRepositories() {
        const url = `/api/repositories/${this.username}`;
        const params = new URLSearchParams({
            ...this.filters
        });

        const response = await fetch(`${url}?${params}`);
        const data = await response.json();
        
        this.repositories = data;
        this.filteredRepositories = data;
        this.renderRepositories();
    }

    async loadStats() {
        const stats = this.calculateStats(this.repositories);
        this.updateStatsCards(stats);
    }

    calculateStats(repositories) {
        return {
            totalRepos: repositories.length,
            totalStars: repositories.reduce((sum, repo) => sum + repo.stargazers_count, 0),
            totalForks: repositories.reduce((sum, repo) => sum + repo.forks_count, 0),
            totalIssues: repositories.reduce((sum, repo) => sum + repo.open_issues_count, 0)
        };
    }

    updateStatsCards(stats) {
        document.getElementById('total-repos').textContent = stats.totalRepos.toLocaleString();
        document.getElementById('total-stars').textContent = stats.totalStars.toLocaleString();
        document.getElementById('total-forks').textContent = stats.totalForks.toLocaleString();
        document.getElementById('total-issues').textContent = stats.totalIssues.toLocaleString();
    }

    renderRepositories() {
        const container = document.getElementById('repository-container');
        container.innerHTML = '';
        
        this.filteredRepositories.forEach(repo => {
            const card = this.createRepositoryCard(repo);
            container.appendChild(card);
        });
    }

    createRepositoryCard(repo) {
        const card = document.createElement('div');
        card.className = 'col-lg-4 col-md-6 mb-4';
        card.innerHTML = `
            <div class="repository-card" data-repo="${repo.owner.login}/${repo.name}">
                <div class="repo-header">
                    <a href="${repo.html_url}" target="_blank" class="repo-name">${repo.name}</a>
                    <button class="btn btn-sm btn-outline-warning favorite-btn" 
                            onclick="dashboard.toggleFavorite('${repo.owner.login}', '${repo.name}')">
                        <i class="fas fa-star"></i>
                    </button>
                </div>
                <p class="repo-description">${repo.description || 'No description available'}</p>
                <div class="repo-stats">
                    <span class="repo-stat">
                        <i class="fas fa-star"></i> ${repo.stargazers_count.toLocaleString()}
                    </span>
                    <span class="repo-stat">
                        <i class="fas fa-code-branch"></i> ${repo.forks_count.toLocaleString()}
                    </span>
                    <span class="repo-stat">
                        <i class="fas fa-exclamation-circle"></i> ${repo.open_issues_count}
                    </span>
                    <span class="repo-stat">
                        <i class="fas fa-code"></i> ${repo.language || 'N/A'}
                    </span>
                </div>
                <div class="repo-topics">
                    ${(repo.topics || []).slice(0, 3).map(topic => 
                        `<span class="topic-badge">${topic}</span>`
                    ).join('')}
                </div>
                <div class="repo-actions mt-2">
                    <button class="btn btn-sm btn-outline-primary" onclick="dashboard.viewDetails('${repo.owner.login}', '${repo.name}')">
                        <i class="fas fa-eye"></i> Details
                    </button>
                    <button class="btn btn-sm btn-outline-success" onclick="dashboard.compareRepo('${repo.owner.login}', '${repo.name}')">
                        <i class="fas fa-balance-scale"></i> Compare
                    </button>
                </div>
            </div>
        `;
        return card;
    }

    async loadCharts() {
        const languages = this.getLanguageDistribution(this.repositories);
        const activity = this.getActivityData(this.repositories);
        
        this.renderLanguagesChart(languages);
        this.renderActivityChart(activity);
    }

    getLanguageDistribution(repositories) {
        const languages = {};
        repositories.forEach(repo => {
            if (repo.language) {
                languages[repo.language] = (languages[repo.language] || 0) + 1;
            }
        });
        return languages;
    }

    getActivityData(repositories) {
        const activity = {};
        repositories.forEach(repo => {
            const date = new Date(repo.updated_at).toISOString().split('T')[0];
            activity[date] = (activity[date] || 0) + 1;
        });
        return activity;
    }

    renderLanguagesChart(data) {
        const ctx = document.getElementById('languages-chart').getContext('2d');
        
        if (window.languagesChart) {
            window.languagesChart.destroy();
        }
        
        window.languagesChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(data),
                datasets: [{
                    data: Object.values(data),
                    backgroundColor: [
                        '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
                        '#FF9F40', '#FF6384', '#C9CBCF', '#4BC0C0', '#FF6384'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    renderActivityChart(data) {
        const ctx = document.getElementById('activity-chart').getContext('2d');
        
        if (window.activityChart) {
            window.activityChart.destroy();
        }
        
        const labels = Object.keys(data).sort();
        const values = labels.map(label => data[label]);
        
        window.activityChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Repository Updates',
                    data: values,
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    handleSearch(e) {
        const query = e.target.value;
        this.filteredRepositories = this.repositories.filter(repo => 
            repo.name.toLowerCase().includes(query.toLowerCase()) ||
            (repo.description && repo.description.toLowerCase().includes(query.toLowerCase()))
        );
        this.renderRepositories();
    }

    handleThemeChange(e) {
        const theme = e.target.value;
        this.setTheme(theme);
    }

    toggleTheme() {
        const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        this.setTheme(newTheme);
    }

    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        this.settings.theme = theme;
        this.saveSettings();
    }

    setupTheme() {
        const savedTheme = localStorage.getItem('theme') || 'light';
        this.setTheme(savedTheme);
    }

    setupRealTimeUpdates() {
        if (this.settings.autoRefresh) {
            setInterval(() => {
                this.loadDashboard();
            }, this.settings.refreshInterval * 1000);
        }
    }

    loadSettings() {
        const saved = localStorage.getItem('dashboard-settings');
        if (saved) {
            this.settings = { ...this.settings, ...JSON.parse(saved) };
        }
    }

    saveSettings() {
        localStorage.setItem('dashboard-settings', JSON.stringify(this.settings));
    }

    showLoading(show) {
        const loading = document.getElementById('loading-screen');
        if (loading) {
            loading.style.display = show ? 'flex' : 'none';
        }
    }

    showError(message) {
        alert(message);
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    applyFilters() {
        const languageCheckboxes = document.querySelectorAll('#language-checkboxes input:checked');
        const languages = Array.from(languageCheckboxes).map(cb => cb.value);
        
        const dateFrom = document.getElementById('date-from').value;
        const dateTo = document.getElementById('date-to').value;
        
        this.filters = {
            languages: languages,
            date_range: dateFrom && dateTo ? { start: dateFrom, end: dateTo } : null
        };
        
        this.currentPage = 1;
        this.loadRepositories();
    }

    clearFilters() {
        this.filters = {};
        document.getElementById('quick-search').value = '';
        document.querySelectorAll('#language-checkboxes input').forEach(cb => cb.checked = false);
        document.getElementById('date-from').value = '';
        document.getElementById('date-to').value = '';
        
        this.currentPage = 1;
        this.loadRepositories();
    }
}

// Initialize dashboard when DOM is loaded
let dashboard;
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new AdvancedDashboard();
});

// Global functions for onclick handlers
window.applyFilters = () => dashboard.applyFilters();
window.clearFilters = () => dashboard.clearFilters();
window.saveSettings = () => dashboard.saveSettings();
window.exportData = () => alert('Export functionality - Coming soon!');
