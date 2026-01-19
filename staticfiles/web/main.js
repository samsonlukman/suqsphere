// Main JavaScript for Web App
// API Base URL
const API_BASE_URL = window.location.origin;

// Utility Functions
function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (seconds < 60) return 'just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    return date.toLocaleDateString();
}

function ensureHttps(url) {
    if (!url) return null;
    if (url.startsWith('http://') || url.startsWith('https://')) {
        return url;
    }
    return `${API_BASE_URL}${url}`;
}

// Load notifications count
function loadNotificationCount() {
    $.ajax({
        url: `${API_BASE_URL}/api/notifications`,
        method: 'GET',
        headers: {
            'X-CSRFToken': csrftoken
        },
        success: function(data) {
            const notifications = data.results || data;
            const unreadCount = notifications.filter(n => !n.is_read).length;
            const badge = $('#notification-badge');
            if (unreadCount > 0) {
                badge.text(unreadCount).show();
            } else {
                badge.hide();
            }
        },
        error: function(xhr) {
            console.error('Failed to load notifications:', xhr);
        }
    });
}

// Load trending posts
function loadTrendingPosts() {
    $.ajax({
        url: `${API_BASE_URL}/api/random-posts`,
        method: 'GET',
        data: { limit: 5 },
        headers: {
            'X-CSRFToken': csrftoken
        },
        success: function(data) {
            const container = $('#trending-posts');
            const posts = data.results || data;
            if (posts && posts.length > 0) {
                let html = '';
                posts.slice(0, 5).forEach(post => {
                    html += `
                        <div class="mb-3 pb-3 border-bottom">
                            <small class="text-muted">${formatDate(post.timestamp)}</small>
                            <p class="mb-1" style="font-size: 0.9em;">${post.postContent ? post.postContent.substring(0, 80) + '...' : 'No content'}</p>
                            <small class="text-muted">
                                <i class="fas fa-heart"></i> ${post.total_reactions || 0}
                                <i class="fas fa-comment ms-2"></i> ${post.total_comments || 0}
                            </small>
                        </div>
                    `;
                });
                container.html(html);
            } else {
                container.html('<p class="text-muted">No trending posts</p>');
            }
        },
        error: function(xhr) {
            console.error('Error loading trending posts:', xhr);
            $('#trending-posts').html('<p class="text-muted">Failed to load</p>');
        }
    });
}

// Load suggested friends
function loadSuggestedFriends() {
    $.ajax({
        url: `${API_BASE_URL}/api/friends/`,
        method: 'GET',
        headers: {
            'X-CSRFToken': csrftoken
        },
        success: function(data) {
            const container = $('#suggested-friends');
            const friends = data.results || data;
            if (friends && friends.length > 0) {
                let html = '';
                friends.slice(0, 5).forEach(friend => {
                    const avatar = friend.profile_pics ? ensureHttps(friend.profile_pics) : '/static/network/favicon.png';
                    html += `
                        <div class="d-flex align-items-center mb-3">
                            <img src="${avatar}" alt="${friend.username}" 
                                 class="rounded-circle me-2" width="40" height="40" style="object-fit: cover;">
                            <div class="flex-grow-1">
                                <strong style="font-size: 0.9em;">${friend.first_name || ''} ${friend.last_name || ''}</strong>
                                <br><small class="text-muted">@${friend.username || 'unknown'}</small>
                            </div>
                        </div>
                    `;
                });
                container.html(html);
            } else {
                container.html('<p class="text-muted">No suggestions</p>');
            }
        },
        error: function(xhr) {
            console.error('Error loading suggested friends:', xhr);
            $('#suggested-friends').html('<p class="text-muted">Failed to load</p>');
        }
    });
}

// Initialize on page load
$(document).ready(function() {
    loadNotificationCount();
    // Only load sidebars if they exist
    if ($('#trending-posts').length) loadTrendingPosts();
    if ($('#suggested-friends').length) loadSuggestedFriends();
    
    // Refresh notification count every 30 seconds
    setInterval(loadNotificationCount, 30000);
});

// Post Reactions
function toggleReaction(postId, reactionType) {
    $.ajax({
        url: `${API_BASE_URL}/api/posts/${postId}/add-remove-reaction/${reactionType}/`,
        method: 'POST',
        success: function(data) {
            // Update reaction counts
            $(`#post-${postId}-reactions`).text(data.total_reactions || 0);
            // Update button state
            const btn = $(`#reaction-btn-${postId}-${reactionType}`);
            if (data.has_reacted) {
                btn.addClass('active');
            } else {
                btn.removeClass('active');
            }
        },
        error: function() {
            alert('Failed to update reaction');
        }
    });
}

// Add Comment
function addComment(postId, content) {
    $.ajax({
        url: `${API_BASE_URL}/api/comments/`,
        method: 'POST',
        data: {
            post: postId,
            content: content
        },
        success: function(data) {
            // Reload comments
            loadComments(postId);
            // Clear input
            $(`#comment-input-${postId}`).val('');
        },
        error: function() {
            alert('Failed to add comment');
        }
    });
}

// Load Comments
function loadComments(postId) {
    $.ajax({
        url: `${API_BASE_URL}/api/comments/`,
        method: 'GET',
        data: { post: postId },
        success: function(data) {
            const container = $(`#comments-${postId}`);
            let html = '';
            if (data.results && data.results.length > 0) {
                data.results.forEach(comment => {
                    const avatar = comment.author?.profile_pics ? ensureHttps(comment.author.profile_pics) : '/static/network/favicon.png';
                    html += `
                        <div class="comment-item mb-3">
                            <div class="d-flex">
                                <img src="${avatar}" alt="${comment.author?.username}" 
                                     class="rounded-circle me-2" width="32" height="32" style="object-fit: cover;">
                                <div class="flex-grow-1">
                                    <strong>${comment.author?.username || 'Unknown'}</strong>
                                    <p class="mb-1">${comment.content}</p>
                                    <small class="text-muted">${formatDate(comment.timestamp)}</small>
                                </div>
                            </div>
                        </div>
                    `;
                });
            } else {
                html = '<p class="text-muted">No comments yet</p>';
            }
            container.html(html);
        },
        error: function() {
            $(`#comments-${postId}`).html('<p class="text-danger">Failed to load comments</p>');
        }
    });
}

