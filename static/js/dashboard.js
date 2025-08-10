/**
 * DevOps Dashboard JavaScript
 * Handles GitHub API integration and Chart.js visualizations
 */

// Global variables
let currentUsername = '';
let currentRepo = '';
let charts = {};

// API endpoints
const API_BASE = '/api';

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

function initializeDashboard() {
    // Set up event listeners
    document.getElementById('username').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            loadRepositoryData();
        }
    });
    
    document.getElementById('repository').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            loadRepositoryData();
        }
    });
    
    // Check if we have GitHub token configured
    checkHealth();
}

// Health check
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();
        
        if (!data.github_token_configured) {
            showError('GitHub token not configured. Please set up your .env file with GITHUB_TOKEN.');
        }
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

// Main function to load repository data
async function loadRepositoryData() {
    const username = document.getElementById('username').value.trim();
    const repo = document.getElementById('repository').value.trim();
    
    if (!username) {
        showError('Please enter a GitHub username');
        return;
    }
    
    currentUsername = username;
    currentRepo = repo;
    
    showLoading(true);
    hideError();
    
    try {
        if (repo) {
            // Load specific repository
            await loadSpecificRepository(username, repo);
        } else {
            // Load all repositories for user
            await loadUserRepositories(username);
        }
    } catch (error) {
        console.error('Error loading data:', error);
        showError(`Error loading data: ${error.message}`);
    } finally {
        showLoading(false);
    }
}

// Load all repositories for a user
async function loadUserRepositories(username) {
    const response = await fetch(`${API_BASE}/repositories/${username}`);
    
    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const repositories = await response.json();
    
    if (repositories.length === 0) {
        showError('No repositories found for this user');
        return;
    }
    
    displayRepositoryStats(repositories);
}

// Load specific repository
async function loadSpecificRepository(username, repo) {
    const response = await fetch(`${API_BASE}/repository/${username}/${repo}`);
    
    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const repoData = await response.json();
    displaySingleRepository(repoData);
}

// Display repository statistics
function displayRepositoryStats(repositories) {
    const statsSection = document.getElementById('statsSection');
    statsSection.style.display = 'block';
    
    // Calculate totals
    const totalStars = repositories.reduce((sum, repo) => sum + repo.stargazers_count, 0);
    const totalForks = repositories.reduce((sum, repo) => sum + repo.forks_count, 0);
    const totalIssues = repositories.reduce((sum, repo) => sum + repo.open_issues_count, 0);
    const totalSize = repositories.reduce((sum, repo) => sum + repo.size, 0);
    
    // Update stats cards
    document.getElementById('totalStars').textContent = totalStars.toLocaleString();
    document.getElementById('totalForks').textContent = totalForks.toLocaleString();
    document.getElementById('totalIssues').textContent = totalIssues.toLocaleString();
    document.getElementById('repoSize').textContent = totalSize.toLocaleString();
    
    // Create charts
    createLanguageChart(repositories);
    createActivityChart(repositories);
    
    // Display repository list
    displayRepositoryList(repositories);
}

// Display single repository details
function displaySingleRepository(repoData) {
    const statsSection = document.getElementById('statsSection');
    statsSection.style.display = 'block';
    
    // Update stats cards
    document.getElementById('totalStars').textContent = repoData.stars.toLocaleString();
    document.getElementById('totalForks').textContent = repoData.forks.toLocaleString();
    document.getElementById('totalIssues').textContent = repoData.open_issues.toLocaleString();
    document.getElementById('repoSize').textContent = repoData.size.toLocaleString();
    
    // Create charts
    createLanguageChart([repoData]);
    createActivityChart([repoData]);
    
    // Display repository details
    displayRepositoryDetails(repoData);
    
    // Display contributors
    displayContributors(repoData.contributors);
}

// Create language distribution chart
function createLanguageChart(repositories) {
    const ctx = document.getElementById('languageChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (charts.languageChart) {
        charts.languageChart.destroy();
    }
    
    // Aggregate languages across all repositories
    const languageStats = {};
    repositories.forEach(repo => {
        if (repo.languages) {
            Object.entries(repo.languages).forEach(([lang, bytes]) => {
                languageStats[lang] = (languageStats[lang] || 0) + bytes;
            });
        }
    });
    
    const labels = Object.keys(languageStats);
    const data = Object.values(languageStats);
    const colors = generateColors(labels.length);
    
    charts.languageChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors,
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
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${formatBytes(value)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

// Create activity chart
function createActivityChart(repositories) {
    const ctx = document.getElementById('activityChart').getContext('2d');
    
    // Destroy existing chart if it exists
    if (charts.activityChart) {
        charts.activityChart.destroy();
    }
    
    // Prepare data
    const labels = repositories.map(repo => repo.name);
    const stars = repositories.map(repo => repo.stars || repo.stargazers_count || 0);
    const forks = repositories.map(repo => repo.forks || repo.forks_count || 0);
    
    charts.activityChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Stars',
                    data: stars,
                    backgroundColor: 'rgba(255, 193, 7, 0.8)',
                    borderColor: 'rgba(255, 193, 7, 1)',
                    borderWidth: 1
                },
                {
                    label: 'Forks',
                    data: forks,
                    backgroundColor: 'rgba(40, 167, 69, 0.8)',
                    borderColor: 'rgba(40, 167, 69, 1)',
                    borderWidth: 1
                }
            ]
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
                },
                x: {
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                }
            },
            plugins: {
                legend: {
                    position: 'top'
                }
            }
        }
    });
}

// Display repository list
function displayRepositoryList(repositories) {
    const repoList = document.createElement('div');
    repoList.className = 'row mt-4';
    
    repositories.slice(0, 6).forEach(repo => {
        const repoCard = createRepositoryCard(repo);
        repoList.appendChild(repoCard);
    });
    
    // Add to stats section
    const statsSection = document.getElementById('statsSection');
    const existingList = statsSection.querySelector('.row.mt-4');
    if (existingList) {
        existingList.remove();
    }
    statsSection.appendChild(repoList);
}

// Create repository card
function createRepositoryCard(repo) {
    const col = document.createElement('div');
    col.className = 'col-md-4 mb-3';
    
    col.innerHTML = `
        <div class="card h-100">
            <div class="card-body">
                <h6 class="card-title">${repo.name}</h6>
                <p class="card-text small">${repo.description || 'No description'}</p>
                <div class="d-flex justify-content-between">
                    <span><i class="fas fa-star"></i> ${repo.stargazers_count}</span>
                    <span><i class="fas fa-code-branch"></i> ${repo.forks_count}</span>
                    <span><i class="fas fa-exclamation-circle"></i> ${repo.open_issues_count}</span>
                </div>
            </div>
        </div>
    `;
    
    return col;
}

// Display repository details
function displayRepositoryDetailsNow I will create the JavaScript file to handle frontend logic, API calls, and Chart.js rendering:

<create_file>
<path>devops-dashboard/static/js/dashboard.js</path>
<content>
let languageChart = null;
let activityChart = null;

function showLoading(show) {
    const spinner = document.getElementById('loadingSpinner');
    spinner.style.display = show ? 'block' : 'none';
}

function showError(message) {
    const errorAlert = document.getElementById('errorAlert');
    const errorMessage = document.getElementById('errorMessage');
    errorMessage.textContent = message;
    errorAlert.style.display = 'block';
}

function clearError() {
    const errorAlert = document.getElementById('errorAlert');
    errorAlert.style.display = 'none';
}

function clearResults() {
    clearError();
    document.getElementById('statsSection').style.display = 'none';
    document.getElementById('username').value = '';
    document.getElementById('repository').value = '';
    if (languageChart) {
        languageChart.destroy();
        languageChart = null;
    }
    if (activityChart) {
        activityChart.destroy();
        activityChart = null;
    }
    document.getElementById('repositoryDetails').innerHTML = '';
    document.getElementById('contributorsTableBody').innerHTML = '';
}

async function loadRepositoryData() {
    clearError();
    const username = document.getElementById('username').value.trim();
    const repository = document.getElementById('repository').value.trim();

    if (!username) {
        showError('Please enter a GitHub username.');
        return;
    }

    showLoading(true);

    try {
        if (repository) {
            // Fetch specific repository details
            const repoResponse = await fetch(`/api/repository/${username}/${repository}`);
            if (!repoResponse.ok) {
                throw new Error('Repository not found or error fetching repository.');
            }
            const repoData = await repoResponse.json();
            displayRepositoryData(repoData);
        } else {
            // Fetch all repositories for user and aggregate stats
            const reposResponse = await fetch(`/api/repositories/${username}`);
            if (!reposResponse.ok) {
                throw new Error('Error fetching repositories for user.');
            }
            const reposData = await reposResponse.json();
            if (reposData.length === 0) {
                throw new Error('No repositories found for this user.');
            }
            // Aggregate stats for all repos
            const aggregated = aggregateRepositories(reposData);
            displayAggregatedData(aggregated);
        }
    } catch (error) {
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

function aggregateRepositories(repos) {
    let totalStars = 0;
    let totalForks = 0;
    let totalIssues = 0;
    let totalSize = 0;
    let languageTotals = {};

    repos.forEach(repo => {
        totalStars += repo.stargazers_count || 0;
        totalForks += repo.forks_count || 0;
        totalIssues += repo.open_issues_count || 0;
        totalSize += repo.size || 0;

        if (repo.language) {
            languageTotals[repo.language] = (languageTotals[repo.language] || 0) + 1;
        }
    });

    return {
        totalStars,
        totalForks,
        totalIssues,
        totalSize,
        languageTotals,
        repoCount: repos.length
    };
}

function displayAggregatedData(data) {
    document.getElementById('statsSection').style.display = 'block';
    document.getElementById('totalStars').textContent = data.totalStars;
    document.getElementById('totalForks').textContent = data.totalForks;
    document.getElementById('totalIssues').textContent = data.totalIssues;
    document.getElementById('repoSize').textContent = data.totalSize;

    // Language distribution chart
    const labels = Object.keys(data.languageTotals);
    const counts = Object.values(data.languageTotals);

    if (languageChart) {
        languageChart.destroy();
    }

    const ctxLang = document.getElementById('languageChart').getContext('2d');
    languageChart = new Chart(ctxLang, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                label: 'Languages',
                data: counts,
                backgroundColor: generateColors(labels.length),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // Hide activity chart and contributors for aggregated view
    if (activityChart) {
        activityChart.destroy();
        activityChart = null;
    }
    document.getElementById('activityChart').parentElement.parentElement.style.display = 'none';
    document.getElementById('contributorsTableBody').innerHTML = '';
    document.getElementById('repositoryDetails').innerHTML = '';
}

function displayRepositoryData(repo) {
    document.getElementById('statsSection').style.display = 'block';
    document.getElementById('totalStars').textContent = repo.stars;
    document.getElementById('totalForks').textContent = repo.forks;
    document.getElementById('totalIssues').textContent = repo.open_issues;
    document.getElementById('repoSize').textContent = repo.size;

    // Show activity chart container
    document.getElementById('activityChart').parentElement.parentElement.style.display = 'block';

    // Language distribution chart
    const languages = repo.languages || {};
    const labels = Object.keys(languages);
    const counts = Object.values(languages);

    if (languageChart) {
        languageChart.destroy();
    }

    const ctxLang = document.getElementById('languageChart').getContext('2d');
    languageChart = new Chart(ctxLang, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                label: 'Languages',
                data: counts,
                backgroundColor: generateColors(labels.length),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // Repository activity chart (example: stars, forks, issues over time)
    // For simplicity, we will show stars, forks, and open issues as bar chart
    if (activityChart) {
        activityChart.destroy();
    }

    const ctxAct = document.getElementById('activityChart').getContext('2d');
    activityChart = new Chart(ctxAct, {
        type: 'bar',
        data: {
            labels: ['Stars', 'Forks', 'Open Issues'],
            datasets: [{
                label: 'Count',
                data: [repo.stars, repo.forks, repo.open_issues],
                backgroundColor: ['#f1c40f', '#2ecc71', '#e74c3c']
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    precision: 0
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });

    // Repository details
    const detailsDiv = document.getElementById('repositoryDetails');
    detailsDiv.innerHTML = `
        <p><strong>Name:</strong> <a href="${repo.url}" target="_blank">${repo.name}</a></p>
        <p><strong>Description:</strong> ${repo.description || 'No description'}</p>
        <p><strong>Primary Language:</strong> ${repo.language || 'N/A'}</p>
        <p><strong>Created At:</strong> ${new Date(repo.created_at).toLocaleDateString()}</p>
        <p><strong>Last Updated:</strong> ${new Date(repo.updated_at).toLocaleDateString()}</p>
        <p><strong>Last Push:</strong> ${new Date(repo.pushed_at).toLocaleDateString()}</p>
    `;

    // Contributors table
    const contributorsBody = document.getElementById('contributorsTableBody');
    contributorsBody.innerHTML = '';
    if (repo.contributors && repo.contributors.length > 0) {
        repo.contributors.forEach(contributor => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><img src="${contributor.avatar_url}" alt="${contributor.login}" class="avatar-img"></td>
                <td>${contributor.login}</td>
                <td>${contributor.contributions}</td>
                <td><a href="${contributor.html_url}" target="_blank">Profile</a></td>
            `;
            contributorsBody.appendChild(row);
        });
    } else {
        contributorsBody.innerHTML = '<tr><td colspan="4">No contributors found.</td></tr>';
    }
}

function generateColors(count) {
    const colors = [
        '#3498db', '#e74c3c', '#2ecc71', '#9b59b6', '#f1c40f',
        '#e67e22', '#1abc9c', '#34495e', '#7f8c8d', '#d35400'
    ];
    let result = [];
    for (let i = 0; i < count; i++) {
        result.push(colors[i % colors.length]);
    }
    return result;
}

function refreshData() {
    const username = document.getElementById('username').value.trim();
    const repository = document.getElementById('repository').value.trim();
    if (username) {
        loadRepositoryData();
    }
}

// Optional: Load example data on page load
// window.onload = () => {
//     document.getElementById('username').value = 'octocat';
//     loadRepositoryData();
// };
