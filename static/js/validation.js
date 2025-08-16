/**
 * Frontend validation and responsive utilities
 */

class FrontendValidator {
    static validateUsername(username) {
        if (!username || username.trim().length === 0) {
            return { valid: false, message: "Username is required" };
        }
        if (username.length < 1 || username.length > 39) {
            return { valid: false, message: "Username must be between 1 and 39 characters" };
        }
        if (!/^[a-zA-Z0-9]([a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?$/.test(username)) {
            return { valid: false, message: "Invalid username format" };
        }
        return { valid: true };
    }

    static validateRepository(repo) {
        if (repo && repo.length > 0) {
            if (repo.length > 100) {
                return { valid: false, message: "Repository name too long" };
            }
            if (!/^[a-zA-Z0-9_.-]+$/.test(repo)) {
                return { valid: false, message: "Invalid repository name format" };
            }
        }
        return { valid: true };
    }

    static sanitizeInput(input) {
        return input.replace(/[<>\"\'&]/g, '').trim();
    }
}

class LoadingManager {
    constructor() {
        this.loadingElements = new Map();
    }

    showLoading(elementId, message = "Loading...") {
        const element = document.getElementById(elementId);
        if (element) {
            const originalContent = element.innerHTML;
            this.loadingElements.set(elementId, originalContent);
            
            element.innerHTML = `
                <div class="loading-container">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">${message}</span>
                    </div>
                    <p class="mt-2">${message}</p>
                </div>
            `;
        }
    }

    hideLoading(elementId) {
        const element = document.getElementById(elementId);
        const originalContent = this.loadingElements.get(elementId);
        if (element && originalContent) {
            element.innerHTML = originalContent;
            this.loadingElements.delete(elementId);
        }
    }
}

class ResponsiveManager {
    constructor() {
        this.breakpoints = {
            mobile: 768,
            tablet: 1024,
            desktop: 1200
        };
        this.init();
    }

    init() {
        this.handleResize();
        window.addEventListener('resize', () => this.handleResize());
    }

    handleResize() {
        const width = window.innerWidth;
        const body = document.body;
        
        // Remove existing classes
        body.classList.remove('mobile', 'tablet', 'desktop');
        
        // Add appropriate class
        if (width <= this.breakpoints.mobile) {
            body.classList.add('mobile');
        } else if (width <= this.breakpoints.tablet) {
            body.classList.add('tablet');
        } else {
            body.classList.add('desktop');
        }
        
        this.adjustLayout();
    }

    adjustLayout() {
        const isMobile = document.body.classList.contains('mobile');
        
        // Adjust chart sizes
        const charts = document.querySelectorAll('.chart-container');
        charts.forEach(chart => {
            if (isMobile) {
                chart.style.height = '250px';
            } else {
                chart.style.height = '300px';
            }
        });
        
        // Adjust table responsiveness
        const tables = document.querySelectorAll('.table-responsive');
        tables.forEach(table => {
            if (isMobile) {
                table.classList.add('table-sm');
            } else {
                table.classList.remove('table-sm');
            }
        });
    }
}

class NotificationManager {
    constructor() {
        this.notificationContainer = null;
        this.init();
    }

    init() {
        this.createNotificationContainer();
    }

    createNotificationContainer() {
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 9999;
                max-width: 400px;
            `;
            document.body.appendChild(container);
            this.notificationContainer = container;
        }
    }

    showNotification(message, type = 'info', duration = 5000) {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show`;
        notification.style.cssText = `
            margin-bottom: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        `;
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        this.notificationContainer.appendChild(notification);
        
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, duration);
    }
}

// Initialize responsive manager
const responsiveManager = new ResponsiveManager();
const notificationManager = new NotificationManager();
const loadingManager = new LoadingManager();

// Export for use in other files
window.FrontendValidator = FrontendValidator;
window.LoadingManager = loadingManager;
window.NotificationManager = notificationManager;
