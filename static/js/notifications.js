// Notification Service
class NotificationManager {
    constructor() {
        this.userId = localStorage.getItem('userId') || this.generateUserId();
        this.preferences = {};
        this.isSupported = 'Notification' in window && 'serviceWorker' in navigator;
        
        this.init();
    }

    generateUserId() {
        const userId = 'user_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('userId', userId);
        return userId;
    }

    async init() {
        await this.loadPreferences();
        this.setupEventListeners();
        this.updateUI();
        this.loadNotificationHistory();
        this.loadNotificationStats();
    }

    async loadPreferences() {
        try {
            const response = await fetch(`/api/notifications/preferences/${this.userId}`);
            this.preferences = await response.json();
            this.updatePreferenceForm();
        } catch (error) {
            console.error('Failed to load preferences:', error);
            this.preferences = this.getDefaultPreferences();
        }
    }

    getDefaultPreferences() {
        return {
            web_push_enabled: true,
            email_enabled: false,
            email: '',
            new_stars_alert: true,
            new_issues_alert: true,
            new_commits_alert: true,
            new_prs_alert: true
        };
    }

    updatePreferenceForm() {
        document.getElementById('webPushEnabled').checked = this.preferences.web_push_enabled === 'true';
        document.getElementById('emailEnabled').checked = this.preferences.email_enabled === 'true';
        document.getElementById('emailAddress').value = this.preferences.email || '';
        document.getElementById('newStarsAlert').checked = this.preferences.new_stars_alert === 'true';
        document.getElementById('newIssuesAlert').checked = this.preferences.new_issues_alert === 'true';
        document.getElementById('newCommitsAlert').checked = this.preferences.new_commits_alert === 'true';
        document.getElementById('newPRsAlert').checked = this.preferences.new_prs_alert === 'true';
        
        this.toggleEmailSettings();
    }

    setupEventListeners() {
        // Form submission
        document.getElementById('notificationPreferencesForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.savePreferences();
        });

        // Email toggle
        document.getElementById('emailEnabled').addEventListener('change', () => {
            this.toggleEmailSettings();
        });

        // Notification buttons
        document.getElementById('enableNotifications').addEventListener('click', () => {
            this.requestNotificationPermission();
        });

        document.getElementById('disableNotifications').addEventListener('click', () => {
            this.disableNotifications();
        });
    }

    toggleEmailSettings() {
        const emailEnabled = document.getElementById('emailEnabled').checked;
        document.getElementById('emailSettings').style.display = emailEnabled ? 'block' : 'none';
    }

    async savePreferences() {
        const preferences = {
            web_push_enabled: document.getElementById('webPushEnabled').checked.toString(),
            email_enabled: document.getElementById('emailEnabled').checked.toString(),
            email: document.getElementById('emailAddress').value,
            new_stars_alert: document.getElementById('newStarsAlert').checked.toString(),
            new_issues_alert: document.getElementById('newIssuesAlert').checked.toString(),
            new_commits_alert: document.getElementById('newCommitsAlert').checked.toString(),
            new_prs_alert: document.getElementById('newPRsAlert').checked.toString()
        };

        try {
            const response = await fetch(`/api/notifications/preferences/${this.userId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(preferences)
            });

            const result = await response.json();
            if (result.success) {
                this.preferences = preferences;
                this.showAlert('Preferences saved successfully!', 'success');
            } else {
                this.showAlert('Failed to save preferences', 'danger');
            }
        } catch (error) {
            console.error('Error saving preferences:', error);
            this.showAlert('Error saving preferences', 'danger');
        }
    }

    async requestNotificationPermission() {
        if (!this.isSupported) {
            this.showAlert('Notifications not supported in this browser', 'warning');
            return;
        }

        try {
            const permission = await Notification.requestPermission();
            if (permission === 'granted') {
                await this.registerServiceWorker();
                this.updateUI();
                this.showAlert('Notifications enabled successfully!', 'success');
            } else {
                this.showAlert('Notification permission denied', 'warning');
            }
        } catch (error) {
            console.error('Error requesting notification permission:', error);
            this.showAlert('Error enabling notifications', 'danger');
        }
    }

    async registerServiceWorker() {
        try {
            const registration = await navigator.serviceWorker.register('/static/js/notification-sw.js');
            console.log('Service Worker registered:', registration);
            
            // Register with backend
            await fetch('/api/notifications/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    user_id: this.userId,
                    preferences: this.preferences
                })
            });
        } catch (error) {
            console.error('Service Worker registration failed:', error);
        }
    }

    async disableNotifications() {
        try {
            if ('serviceWorker' in navigator) {
                const registrations = await navigator.serviceWorker.getRegistrations();
                registrations.forEach(registration => {
                    registration.unregister();
                });
            }
            
            this.updateUI();
            this.showAlert('Notifications disabled', 'info');
        } catch (error) {
            console.error('Error disabling notifications:', error);
        }
    }

    updateUI() {
        if (!this.isSupported) {
            document.getElementById('notificationStatus').innerHTML = 
                '<div class="alert alert-warning">Notifications not supported in this browser</div>';
            return;
        }

        Notification.requestPermission().then(permission => {
            const enableBtn = document.getElementById('enableNotifications');
            const disableBtn = document.getElementById('disableNotifications');
            
            if (permission === 'granted') {
                enableBtn.style.display = 'none';
                disableBtn.style.display = 'inline-block';
                document.getElementById('notificationStatus').innerHTML = 
                    '<div class="alert alert-success">Notifications are enabled</div>';
            } else {
                enableBtn.style.display = 'inline-block';
                disableBtn.style.display = 'none';
                document.getElementById('notificationStatus').innerHTML = 
                    '<div class="alert alert-info">Click to enable notifications</div>';
            }
        });
    }

    async loadNotificationHistory() {
        try {
            const response = await fetch(`/api/notifications/${this.userId}?limit=10`);
            const notifications = await response.json();
            
            const historyDiv = document.getElementById('notificationHistory');
            if (notifications.length === 0) {
                historyDiv.innerHTML = '<p class="text-muted">No notifications yet</p>';
                return;
            }

            historyDiv.innerHTML = notifications.map(notification => `
                <div class="notification-item mb-2 p-2 border-bottom">
                    <div class="d-flex justify-content-between">
                        <strong>${notification.title}</strong>
                        <small class="text-muted">${new Date(notification.timestamp).toLocaleString()}</small>
                    </div>
                    <p class="mb-1">${notification.message}</p>
                    ${!notification.read ? '<span class="badge bg-primary">New</span>' : ''}
                </div>
            `).join('');
        } catch (error) {
            console.error('Error loading notification history:', error);
            document.getElementById('notificationHistory').innerHTML = 
                '<p class="text-danger">Failed to load notifications</p>';
        }
    }

    async loadNotificationStats() {
        try {
            const response = await fetch(`/api/notifications/stats/${this.userId}`);
            const stats = await response.json();
            
            const statsDiv = document.getElementById('notificationStats');
            statsDiv.innerHTML = `
                <p><strong>Total:</strong> ${stats.total || 0}</p>
                <p><strong>Unread:</strong> ${stats.unread || 0}</p>
                <p><strong>Last:</strong> ${stats.last_notification ? new Date(stats.last_notification).toLocaleString() : 'Never'}</p>
            `;
        } catch (error) {
            console.error('Error loading notification stats:', error);
            document.getElementById('notificationStats').innerHTML = 
                '<p class="text-danger">Failed to load stats</p>';
        }
    }

    async sendTestNotification(title, message) {
        try {
            const response = await fetch('/api/notifications/send', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    user_id: this.userId,
                    title: title,
                    message: message,
                    type: 'web_push'
                })
            });

            const result = await response.json();
            if (result.success) {
                this.showAlert('Test notification sent!', 'success');
                this.loadNotificationHistory();
            } else {
                this.showAlert('Failed to send test notification', 'danger');
            }
        } catch (error) {
            console.error('Error sending test notification:', error);
            this.showAlert('Error sending test notification', 'danger');
        }
    }

    showAlert(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.querySelector('.container').insertBefore(alertDiv, document.querySelector('.container').firstChild);
        
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// Global functions
function sendTestNotification() {
    const title = document.getElementById('testTitle').value;
    const message = document.getElementById('testMessage').value;
    
    if (window.notificationManager) {
        window.notificationManager.sendTestNotification(title, message);
    }
    
    const modal = bootstrap.Modal.getInstance(document.getElementById('testNotificationModal'));
    modal.hide();
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.notificationManager = new NotificationManager();
});

// Add test notification button to dashboard
if (window.location.pathname === '/') {
    document.addEventListener('DOMContentLoaded', () => {
        const testBtn = document.createElement('button');
        testBtn.className = 'btn btn-outline-primary btn-sm ms-2';
        testBtn.innerHTML = '<i class="fas fa-bell"></i> Test Notification';
        testBtn.onclick = () => {
            const modal = new bootstrap.Modal(document.getElementById('testNotificationModal'));
            modal.show();
        };
        
        const nav = document.querySelector('.navbar-nav');
        if (nav) {
            const li = document.createElement('li');
            li.className = 'nav-item';
            li.appendChild(testBtn);
            nav.appendChild(li);
        }
    });
}
