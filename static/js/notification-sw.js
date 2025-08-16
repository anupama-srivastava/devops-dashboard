// Service Worker for Web Push Notifications
const CACHE_NAME = 'devops-dashboard-notifications-v1';
const NOTIFICATION_CACHE = 'notifications-cache';

// Install event
self.addEventListener('install', (event) => {
    console.log('Service Worker installing...');
    self.skipWaiting();
});

// Activate event
self.addEventListener('activate', (event) => {
    console.log('Service Worker activating...');
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cacheName) => {
                    if (cacheName !== CACHE_NAME && cacheName !== NOTIFICATION_CACHE) {
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
    return self.clients.claim();
});

// Push event - handle incoming push notifications
self.addEventListener('push', (event) => {
    console.log('Push event received:', event);
    
    if (!event.data) {
        console.log('Push event has no data');
        return;
    }

    const data = event.data.json();
    console.log('Push data:', data);

    const options = {
        body: data.message || data.body || 'New notification from DevOps Dashboard',
        icon: data.icon || '/static/icons/icon-192x192.png',
        badge: '/static/icons/badge-72x72.png',
        tag: data.tag || 'devops-dashboard-notification',
        data: {
            url: data.url || '/',
            notificationId: data.id || Date.now().toString()
        },
        actions: data.actions || [
            {
                action: 'view',
                title: 'View Details',
                icon: '/static/icons/view.png'
            },
            {
                action: 'dismiss',
                title: 'Dismiss',
                icon: '/static/icons/dismiss.png'
            }
        ],
        requireInteraction: false,
        vibrate: [200, 100, 200],
        silent: false
    };

    event.waitUntil(
        self.registration.showNotification(data.title || 'DevOps Dashboard', options)
            .then(() => {
                // Cache the notification
                return caches.open(NOTIFICATION_CACHE).then((cache) => {
                    return cache.put(
                        new Request(`/notification/${data.id || Date.now()}`),
                        new Response(JSON.stringify(data))
                    );
                });
            })
    );
});

// Notification click event
self.addEventListener('notificationclick', (event) => {
    console.log('Notification clicked:', event);
    
    event.notification.close();

    const url = event.notification.data?.url || '/';
    
    event.waitUntil(
        clients.matchAll({
            type: 'window',
            includeUncontrolled: true
        }).then((clientList) => {
            // Check if the app is already open
            for (const client of clientList) {
                if (client.url === url && 'focus' in client) {
                    return client.focus();
                }
            }
            
            // Open new window/tab
            if (clients.openWindow) {
                return clients.openWindow(url);
            }
        })
    );
});

// Handle notification actions
self.addEventListener('notificationclick', (event) => {
    const action = event.action;
    const data = event.notification.data;

    if (action === 'view') {
        event.waitUntil(
            clients.openWindow(data.url || '/')
        );
    } else if (action === 'dismiss') {
        // Just close the notification
        event.notification.close();
    }
});

// Background sync for failed notifications
self.addEventListener('sync', (event) => {
    if (event.tag === 'retry-notifications') {
        event.waitUntil(retryFailedNotifications());
    }
});

// Retry failed notifications
async function retryFailedNotifications() {
    try {
        const cache = await caches.open(NOTIFICATION_CACHE);
        const keys = await cache.keys();
        
        for (const request of keys) {
            const response = await cache.match(request);
            if (response) {
                const data = await response.json();
                
                // Try to send the notification again
                await self.registration.showNotification(
                    data.title || 'DevOps Dashboard',
                    {
                        body: data.message || data.body,
                        icon: data.icon || '/static/icons/icon-192x192.png',
                        tag: data.tag || 'retry-notification',
                        data: data
                    }
                );
                
                // Remove from cache after successful retry
                await cache.delete(request);
            }
        }
    } catch (error) {
        console.error('Error retrying notifications:', error);
    }
}

// Handle messages from the main thread
self.addEventListener('message', (event) => {
    console.log('Message received from main thread:', event.data);
    
    if (event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
    
    if (event.data.type === 'GET_NOTIFICATIONS') {
        event.ports[0].postMessage({
            type: 'NOTIFICATIONS_LIST',
            notifications: []
        });
    }
});

// Periodic background sync (if supported)
if ('periodicSync' in self.registration) {
    self.addEventListener('periodicsync', (event) => {
        if (event.tag === 'check-repository-updates') {
            event.waitUntil(checkRepositoryUpdates());
        }
    });
}

// Check for repository updates
async function checkRepositoryUpdates() {
    try {
        // This would typically make API calls to check for updates
        // For now, we'll just log that we're checking
        console.log('Checking for repository updates...');
        
        // In a real implementation, you would:
        // 1. Get user's repositories from cache or API
        // 2. Check for new stars, issues, commits, etc.
        // 3. Send notifications if updates are found
        
    } catch (error) {
        console.error('Error checking repository updates:', error);
    }
}

// Handle fetch events for offline functionality
self.addEventListener('fetch', (event) => {
    // Skip non-GET requests
    if (event.request.method !== 'GET') {
        return;
    }

    // Skip cross-origin requests
    if (!event.request.url.startsWith(self.location.origin)) {
        return;
    }

    event.respondWith(
        caches.match(event.request).then((response) => {
            // Return cached version or fetch from network
            return response || fetch(event.request);
        })
    );
});

// Clean up old notifications
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.open(NOTIFICATION_CACHE).then((cache) => {
            // Clean up notifications older than 7 days
            return cache.keys().then((keys) => {
                const promises = keys.map((key) => {
                    return cache.match(key).then((response) => {
                        if (response) {
                            return response.json().then((data) => {
                                const timestamp = new Date(data.timestamp);
                                const cutoff = new Date();
                                cutoff.setDate(cutoff.getDate() - 7);
                                
                                if (timestamp < cutoff) {
                                    return cache.delete(key);
                                }
                            });
                        }
                    });
                });
                return Promise.all(promises);
            });
        })
    );
});
