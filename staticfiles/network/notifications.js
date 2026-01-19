/**
 * Notifications System - Matching Mobile App
 */

class NotificationsManager {
    constructor() {
        this.notifications = [];
        this.unreadCount = 0;
        this.isLoading = false;
        this.apiBaseUrl = window.location.origin;
        
        this.init();
    }

    init() {
        this.loadNotifications();
        // Refresh notifications every 30 seconds
        setInterval(() => this.loadNotifications(), 30000);
    }

    async loadNotifications() {
        if (this.isLoading) return;
        
        this.isLoading = true;
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/api/notifications`, {
                credentials: 'include',
                headers: { 'Accept': 'application/json' }
            });
            
            if (!response.ok) throw new Error('Failed to load notifications');
            
            const data = await response.json();
            this.notifications = Array.isArray(data.results) ? data.results : Array.isArray(data) ? data : [];
            
            // Count unread notifications
            this.unreadCount = this.notifications.filter(n => !n.is_read).length;
            
            this.updateBadge();
            this.renderNotifications();
        } catch (error) {
            console.error('Error loading notifications:', error);
        } finally {
            this.isLoading = false;
        }
    }

    updateBadge() {
        const badge = document.getElementById('notification-badge');
        if (badge) {
            if (this.unreadCount > 0) {
                badge.textContent = this.unreadCount > 99 ? '99+' : this.unreadCount;
                badge.style.display = 'inline-block';
            } else {
                badge.style.display = 'none';
            }
        }
    }

    renderNotifications() {
        const list = document.getElementById('notifications-list');
        if (!list) return;
        
        if (this.notifications.length === 0) {
            list.innerHTML = '<div class="notifications-empty">No notifications yet.</div>';
            return;
        }
        
        list.innerHTML = this.notifications.map(notification => this.renderNotification(notification)).join('');
    }

    renderNotification(notification) {
        const timestamp = this.formatTimestamp(notification.created_at || notification.timestamp);
        const isRead = notification.is_read || false;
        const icon = this.getNotificationIcon(notification.notification_type);
        const message = this.getNotificationMessage(notification);
        
        return `
            <div class="notification-item ${isRead ? 'read' : 'unread'}" 
                 data-notification-id="${notification.id}"
                 onclick="window.notificationsManager.openNotification(${notification.id}, '${notification.notification_type}', ${notification.related_object_id || 'null'})">
                <div class="notification-icon">
                    <i class="${icon}"></i>
                </div>
                <div class="notification-content">
                    <div class="notification-message">${message}</div>
                    <div class="notification-time">${timestamp}</div>
                </div>
                ${!isRead ? '<div class="notification-dot"></div>' : ''}
            </div>
        `;
    }

    getNotificationIcon(type) {
        const icons = {
            'like': 'fas fa-heart',
            'comment': 'fas fa-comment',
            'follow': 'fas fa-user-plus',
            'mention': 'fas fa-at',
            'post': 'fas fa-image',
            'message': 'fas fa-envelope',
        };
        return icons[type] || 'fas fa-bell';
    }

    getNotificationMessage(notification) {
        const actor = notification.actor || {};
        const actorName = `${actor.first_name || ''} ${actor.last_name || ''}`.trim() || actor.username || 'Someone';
        
        switch (notification.notification_type) {
            case 'like':
                return `${actorName} liked your post`;
            case 'comment':
                return `${actorName} commented on your post`;
            case 'follow':
                return `${actorName} started following you`;
            case 'mention':
                return `${actorName} mentioned you in a post`;
            case 'post':
                return `${actorName} shared a new post`;
            case 'message':
                return `${actorName} sent you a message`;
            default:
                return notification.message || 'New notification';
        }
    }

    async markAsRead(notificationId) {
        try {
            const response = await fetch(
                `${this.apiBaseUrl}/api/notifications/${notificationId}/mark-read/`,
                {
                    method: 'POST',
                    credentials: 'include',
                    headers: { 'Accept': 'application/json' }
                }
            );
            
            if (response.ok) {
                const notification = this.notifications.find(n => n.id === notificationId);
                if (notification) {
                    notification.is_read = true;
                }
                this.unreadCount = Math.max(0, this.unreadCount - 1);
                this.updateBadge();
                this.renderNotifications();
            }
        } catch (error) {
            console.error('Error marking notification as read:', error);
        }
    }

    async markAllAsRead() {
        try {
            const unreadNotifications = this.notifications.filter(n => !n.is_read);
            
            await Promise.all(
                unreadNotifications.map(n => this.markAsRead(n.id))
            );
            
            this.loadNotifications();
        } catch (error) {
            console.error('Error marking all as read:', error);
        }
    }

    openNotification(notificationId, type, objectId) {
        // Mark as read
        this.markAsRead(notificationId);
        
        // Navigate based on notification type
        switch (type) {
            case 'like':
            case 'comment':
            case 'mention':
                if (objectId) {
                    window.location.href = `/post_content/${objectId}/`;
                }
                break;
            case 'follow':
                if (objectId) {
                    window.location.href = `/profile/${objectId}/`;
                }
                break;
            case 'message':
                if (objectId) {
                    window.location.href = `/chat/${objectId}/`;
                }
                break;
        }
    }

    formatTimestamp(timestamp) {
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now - date;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);
        
        if (minutes < 1) return 'just now';
        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        if (days < 7) return `${days}d ago`;
        
        return date.toLocaleDateString();
    }
}

// Global functions for onclick handlers
function toggleNotifications(event) {
    event.preventDefault();
    event.stopPropagation();
    
    const dropdown = document.getElementById('notifications-dropdown');
    if (dropdown) {
        dropdown.style.display = dropdown.style.display === 'none' ? 'block' : 'none';
    }
}

function markAllAsRead() {
    if (window.notificationsManager) {
        window.notificationsManager.markAllAsRead();
    }
}

// Close dropdown when clicking outside
document.addEventListener('click', (e) => {
    const dropdown = document.getElementById('notifications-dropdown');
    const icon = document.querySelector('.notifications-icon');
    
    if (dropdown && icon && !dropdown.contains(e.target) && !icon.contains(e.target)) {
        dropdown.style.display = 'none';
    }
});

// Initialize notifications manager
document.addEventListener('DOMContentLoaded', () => {
    window.notificationsManager = new NotificationsManager();
});

