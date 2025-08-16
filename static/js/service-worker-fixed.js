// Service Worker for DevOps Dashboard - PWA Offline Capabilities (FIXED)
const CACHE_NAME = 'devops-dashboard-v1';
const STATIC_CACHE_NAME = 'devops-static-v1';
const DYNAMIC_CACHE_NAME = 'devops-dynamic-v1';

// Assets to cache
const STATIC_ASSETS = [
    '/',
    '/static/css/enhanced_style.css',
    '/static/js/enhanced_dashboard.js',
    '/static/manifest.json',
    '/static/icons/icon-192.png',
    '/static/icons/icon-512.png',
    '/offline.html',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css',
    'https://cdn.jsdelivr.net/npm/chart.js',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css'
];

// API endpoints to cache strategies
const API_CACHE_PATTERNS = [
    /\/api\/repositories\/.*/,
    /\/api\/repository\/.*/,
    /\/api\/search.*/,
    /\/api\/health/,
    /\/api\/compare.*/
];

// Install event - cache static assets
self.addEventListener('install', (event) => {
    console.log('[SW] Installing service worker...');
    event.waitUntil(
        caches.open(STATIC_CACHE_NAME)
            .then(cache => {
                console.log('[SW] Caching static assets');
                return cache.addAll(STATIC_ASSETS);
            })
            .catch(error => {
                console.error('[SW] Error caching static assets:', error);
            })
    );
    self.skipWaiting();
});

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
    console.log('[SW] Activating service worker...');
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames
                    .filter(name => name !== STATIC_CACHE_NAME && name !== DYNAMIC_CACHE_NAME)
                    .map(name => caches.delete(name))
            );
        })
    );
    self.clients.claim();
});

// Fetch event - handle requests with caching strategies
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);

    // Skip non-GET requests
    if (request.method !== 'GET') {
        return;
    }

    // Handle API requests with network-first strategy
    if (API_CACHE_PATTERNS.some(pattern => pattern.test(url.pathname))) {
        event.respondWith(networkFirstStrategy(request));
        return;
    }

    // Handle static assets with cache-first strategy
    if (STATIC_ASSETS.includes(url.pathname) || 
        request.destination === 'image' || 
        request.destination === 'style' || 
        request.destination === 'script') {
        event.respondWith(cacheFirstStrategy(request));
        return;
    }

    // Handle HTML pages with stale-while-revalidate
    if (request.destination === 'document') {
        event.respondWith(staleWhileRevalidateStrategy(request));
        return;
    }

    // Default: network-first for other requests
    event.respondWith(networkFirstStrategy(request));
});

// Cache-first strategy for static assets
async function cacheFirstStrategy(request) {
    const cached = await caches.match(request);
    if (cached) {
        return cached;
    }
    
    try {
        const response = await fetch(request);
        if (response.status === 200) {
            const cache = await caches.open(DYNAMIC_CACHE_NAME);
            cache.put(request, response.clone());
        }
        return response;
    } catch (error) {
        console.error('[SW] Network error, serving offline fallback');
        return caches.match('/offline.html');
    }
}

// Network-first strategy for API calls
async function networkFirstStrategy(request) {
    try {
        const response = await fetch(request);
        if (response.status === 200) {
            const cache = await caches.open(DYNAMIC_CACHE_NAME);
            cache.put(request, response.clone());
        }
        return response;
    } catch (error) {
        console.log('[SW] Network failed, trying cache');
        const cached = await caches.match(request);
        if (cached) {
            return cached;
        }
        
        // Return offline response for API calls
        return new Response(
            JSON.stringify({ 
                error: 'Offline', 
                message: 'You are currently offline. Showing cached data.',
                timestamp: new Date().toISOString()
            }),
            { 
                status: 503, 
                headers: { 'Content-Type': 'application/json' } 
            }
        );
    }
}

// Stale-while-revalidate strategy for HTML
async function staleWhileRevalidateStrategy(request) {
    const cached = await caches.match(request);
    
    try {
        const response = await fetch(request);
        if (response.status === 200) {
            const cache = await caches.open(DYNAMIC_CACHE_NAME);
            cache.put(request, response.clone());
            return response;
        }
        return cached || caches.match('/offline.html');
    } catch (error) {
        return cached || caches.match('/offline.html');
    }
}

// Background sync for offline actions
self.addEventListener('sync', (event) => {
    if (event.tag === 'background-sync') {
        event.waitUntil(handleBackgroundSync());
    }
});

async function handleBackgroundSync() {
    console.log('[SW] Handling background sync');
    // Handle queued actions when coming back online
    // Implementation for queued actions would go here
}

// Push notification handling
self.addEventListener('push', (event) => {
    console.log('[SW] Push received:', event);
    
    const options = {
        body: 'DevOps Dashboard update available!',
        icon: '/static/icons/icon-192.png',
        badge: '/static/icons/icon-192.png',
        vibrate: [100, 50, 100],
        data: {
            dateOfArrival: Date.now(),
            primaryKey: 1
        },
        actions: [
            {
                action: 'explore',
                title: 'View Dashboard',
                icon: '/static/icons/icon-192.png'
            },
            {
                action: 'close',
                title: 'Close',
                icon: '/static/icons/icon-192.png'
            }
        ]
    };

    event.waitUntil(
        self.registration.showNotification('DevOps Dashboard', options)
    );
});

// Notification click handling
self.addEventListener('notificationclick', (event) => {
    console.log('[SW] Notification click received:', event);
    
    event.notification.close();
    
    if (event.action === 'explore') {
        event.waitUntil(
            clients.openWindow('/')
        );
    }
});

// Periodic background sync
self.addEventListener('periodicsync', (event) => {
    if (event.tag === 'update-cache') {
        event.waitUntil(updateCache());
    }
});

async function updateCache() {
    console.log('[SW] Periodic sync: updating cache');
    // Update cached data periodically
    // This would fetch fresh data from APIs and update caches
}
