/**
 * Modern Feed System - Matching Mobile App Functionality
 * Supports: Friends Feed, All Posts Feed, Endless Scroll, Reactions, Comments
 */

class FeedManager {
    constructor() {
        this.currentFeedType = 'friends'; // 'friends' or 'all'
        this.posts = [];
        this.nextPage = null;
        this.isLoading = false;
        this.isRefreshing = false;
        this.apiBaseUrl = window.location.origin;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        // Check if there are already server-rendered posts
        const container = document.getElementById('posts-container');
        const hasServerPosts = container && container.querySelectorAll('.post-card:not([data-js-loaded])').length > 0;
        
        // Only load via API if no server-rendered posts exist
        // This prevents clearing the container that has product sliders
        if (!hasServerPosts) {
            this.loadInitialFeed();
        }
        // If server-rendered posts exist, don't call loadInitialFeed()
        // This preserves product sliders and server-rendered content
    }

    setupEventListeners() {
        // Feed type switching
        document.querySelectorAll('.feed-type-tab').forEach(tab => {
            tab.addEventListener('click', (e) => {
                e.preventDefault();
                const feedType = e.target.dataset.feedType;
                this.switchFeedType(feedType);
            });
        });

        // Endless scroll
        window.addEventListener('scroll', () => {
            if (this.shouldLoadMore()) {
                this.loadMorePosts();
            }
        });

        // Reaction handlers
        document.addEventListener('click', (e) => {
            if (e.target.closest('.reaction-button')) {
                const button = e.target.closest('.reaction-button');
                const postId = button.dataset.postId;
                const reactionType = button.dataset.reaction;
                this.handleReaction(postId, reactionType);
            }
        });

        // Comments modal
        document.addEventListener('click', (e) => {
            if (e.target.closest('.open-comments')) {
                const postId = e.target.closest('.open-comments').dataset.postId;
                this.openCommentsModal(postId);
            }
        });

        // Image viewer
        document.addEventListener('click', (e) => {
            if (e.target.closest('.post-image')) {
                const img = e.target.closest('.post-image');
                const images = JSON.parse(img.dataset.images || '[]');
                const index = parseInt(img.dataset.index || '0');
                this.openImageViewer(images, index);
            }
        });
    }

    async loadInitialFeed() {
        this.isLoading = true;
        this.posts = [];
        this.nextPage = null;
        
        const url = this.currentFeedType === 'friends' 
            ? `${this.apiBaseUrl}/api/index`
            : `${this.apiBaseUrl}/api/random-posts`;
        
        try {
            const response = await fetch(url, {
                credentials: 'include',
                headers: {
                    'Accept': 'application/json',
                }
            });
            
            if (!response.ok) throw new Error('Failed to load feed');
            
            const data = await response.json();
            this.posts = data.results?.posts || [];
            this.nextPage = data.next;
            
            this.renderPosts();
        } catch (error) {
            console.error('Error loading feed:', error);
            this.showError('Failed to load posts. Please refresh the page.');
        } finally {
            this.isLoading = false;
        }
    }

    async loadMorePosts() {
        if (!this.nextPage || this.isLoading) return;
        
        this.isLoading = true;
        
        try {
            const response = await fetch(this.nextPage, {
                credentials: 'include',
                headers: {
                    'Accept': 'application/json',
                }
            });
            
            if (!response.ok) throw new Error('Failed to load more posts');
            
            const data = await response.json();
            const newPosts = data.results?.posts || [];
            
            this.posts = [...this.posts, ...newPosts];
            this.nextPage = data.next;
            
            this.renderPosts();
        } catch (error) {
            console.error('Error loading more posts:', error);
        } finally {
            this.isLoading = false;
        }
    }

    shouldLoadMore() {
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        const windowHeight = window.innerHeight;
        const documentHeight = document.documentElement.scrollHeight;
        
        // Load more when 80% scrolled
        return (scrollTop + windowHeight) >= (documentHeight * 0.8);
    }

    switchFeedType(feedType) {
        if (this.currentFeedType === feedType) return;
        
        this.currentFeedType = feedType;
        
        // Update active tab
        document.querySelectorAll('.feed-type-tab').forEach(tab => {
            tab.classList.remove('active');
            if (tab.dataset.feedType === feedType) {
                tab.classList.add('active');
            }
        });
        
        // Reload feed
        this.loadInitialFeed();
    }

    renderPosts() {
        const container = document.getElementById('posts-container');
        if (!container) return;
        
        // Preserve product sliders - find and store them
        const productSliders = Array.from(container.querySelectorAll('.products-slider-container'));
        const productSlidersData = productSliders.map(slider => ({
            element: slider,
            nextSibling: slider.nextElementSibling
        }));
        
        // Remove only JS-loaded posts, keep server-rendered posts and product sliders
        const jsLoadedPosts = container.querySelectorAll('.post-card[data-js-loaded="true"]');
        jsLoadedPosts.forEach(card => card.remove());
        
        // Mark new posts as JS-loaded
        const postsHTML = this.posts.map(post => {
            const postHTML = this.renderPost(post);
            return postHTML.replace('<div class="post-card"', '<div class="post-card" data-js-loaded="true"');
        }).join('');
        
        // Append new posts to container (product sliders remain in place)
        const tempDiv = document.createElement('div');
        tempDiv.innerHTML = postsHTML;
        Array.from(tempDiv.children).forEach(post => {
            container.appendChild(post);
        });
        
        // Show loading indicator if more posts available
        if (this.nextPage) {
            const loader = document.getElementById('posts-loader');
            if (loader) {
                loader.style.display = 'block';
            }
        } else {
            const loader = document.getElementById('posts-loader');
            if (loader) {
                loader.style.display = 'none';
            }
        }
    }

    renderPost(post) {
        const totalReactions = (post.total_reactions || 0);
        const totalComments = (post.total_comments || 0);
        const images = post.post_images || [];
        const imagesJson = JSON.stringify(images.map(img => ({
            id: img.id,
            post_image: img.post_image || img.post_image
        })));
        
        const timestamp = this.formatTimestamp(post.timestamp);
        const content = this.truncateContent(post.postContent || '', 200);
        
        return `
            <div class="post-card" data-post-id="${post.id}">
                <div class="post-header">
                    <a href="/profile/${post.user.id}/" class="post-user-link">
                        <img src="${post.user.profile_pics || '/media/post_image/nodp.jpg'}" 
                             class="post-avatar" 
                             alt="${post.user.first_name} ${post.user.last_name}">
                        <div class="post-user-info">
                            <div class="post-user-name">
                                ${post.user.first_name} ${post.user.last_name}
                            </div>
                            <div class="post-user-handle">
                                @${post.user.username} · ${timestamp}
                            </div>
                        </div>
                    </a>
                </div>
                
                <div class="post-content">
                    <p>${this.escapeHtml(content)}</p>
                    ${post.postContent && post.postContent.length > 200 ? 
                        `<a href="/post/${post.id}/" class="read-more-link">See More</a>` : ''}
                </div>
                
                ${images.length > 0 ? this.renderPostImages(images, post.id) : ''}
                
                <div class="post-actions">
                    <button class="post-action reaction-action" data-post-id="${post.id}">
                        <i class="fas fa-heart"></i>
                        <span>${totalReactions}</span>
                    </button>
                    <button class="post-action open-comments" data-post-id="${post.id}">
                        <i class="fas fa-comment"></i>
                        <span>${totalComments}</span>
                    </button>
                    <button class="post-action share-action" data-post-id="${post.id}">
                        <i class="fas fa-share"></i>
                        <span>Share</span>
                    </button>
                </div>
                
                <!-- Hidden reaction buttons -->
                <div class="reactions-menu" data-post-id="${post.id}" style="display: none;">
                    <button class="reaction-button" data-post-id="${post.id}" data-reaction="like">
                        <img src="/media/post_image/black.png" alt="Like">
                    </button>
                    <button class="reaction-button" data-post-id="${post.id}" data-reaction="love">
                        <img src="/media/post_image/mashaa.gif" alt="Love">
                    </button>
                    <button class="reaction-button" data-post-id="${post.id}" data-reaction="haha">
                        <img src="/media/post_image/funny.gif" alt="Haha">
                    </button>
                    <button class="reaction-button" data-post-id="${post.id}" data-reaction="sad">
                        <img src="/media/post_image/sad_emoji.gif" alt="Sad">
                    </button>
                    <button class="reaction-button" data-post-id="${post.id}" data-reaction="shock">
                        <img src="/media/post_image/shock-emoji.gif" alt="Shock">
                    </button>
                </div>
            </div>
        `;
    }

    renderPostImages(images, postId) {
        if (images.length === 1) {
            return `
                <div class="post-image-container">
                    <img src="${images[0].post_image}" 
                         class="post-image" 
                         data-images='${JSON.stringify(images.map(img => img.post_image))}'
                         data-index="0"
                         alt="Post image">
                </div>
            `;
        }
        
        return `
            <div class="post-images-carousel" id="carousel-${postId}">
                <div class="carousel-inner">
                    ${images.map((img, index) => `
                        <div class="carousel-item ${index === 0 ? 'active' : ''}">
                            <img src="${img.post_image}" 
                                 class="post-image"
                                 data-images='${JSON.stringify(images.map(i => i.post_image))}'
                                 data-index="${index}"
                                 alt="Post image">
                        </div>
                    `).join('')}
                </div>
                ${images.length > 1 ? `
                    <button class="carousel-control prev" onclick="this.closest('.post-images-carousel').querySelector('.carousel-item.active').previousElementSibling?.classList.add('active'); this.closest('.post-images-carousel').querySelector('.carousel-item.active').nextElementSibling?.classList.remove('active');">
                        <i class="fas fa-chevron-left"></i>
                    </button>
                    <button class="carousel-control next" onclick="const active = this.closest('.post-images-carousel').querySelector('.carousel-item.active'); active.nextElementSibling?.classList.add('active'); active.classList.remove('active');">
                        <i class="fas fa-chevron-right"></i>
                    </button>
                ` : ''}
            </div>
        `;
    }

    async handleReaction(postId, reactionType) {
        try {
            // Get CSRF token
            const csrfResponse = await fetch(`${this.apiBaseUrl}/api/get-csrf-token/`, {
                credentials: 'include'
            });
            const csrfData = await csrfResponse.json();
            const csrfToken = csrfData.csrf_token;
            
            // Send reaction
            const response = await fetch(
                `${this.apiBaseUrl}/api/posts/${postId}/add-remove-reaction/${reactionType}/`,
                {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrfToken,
                        'Content-Type': 'application/json',
                    },
                    credentials: 'include'
                }
            );
            
            if (response.ok) {
                // Refresh post data
                await this.refreshPost(postId);
            }
        } catch (error) {
            console.error('Error handling reaction:', error);
        }
    }

    async refreshPost(postId) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/api/post/${postId}/`, {
                credentials: 'include'
            });
            const postData = await response.json();
            
            // Update post in the list
            const postIndex = this.posts.findIndex(p => p.id === postId);
            if (postIndex !== -1) {
                this.posts[postIndex] = {
                    ...this.posts[postIndex],
                    total_reactions: postData.total_reactions || 0,
                    total_comments: postData.total_comments || 0,
                };
                this.renderPosts();
            }
        } catch (error) {
            console.error('Error refreshing post:', error);
        }
    }

    openCommentsModal(postId) {
        if (typeof openCommentsModal === 'function') {
            openCommentsModal(postId);
        }
    }

    openImageViewer(images, initialIndex) {
        if (typeof openImageViewer === 'function') {
            openImageViewer(images, initialIndex);
        }
    }

    formatTimestamp(timestamp) {
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now - date;
        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);
        
        if (days > 0) return `${days}d ago`;
        if (hours > 0) return `${hours}h ago`;
        if (minutes > 0) return `${minutes}m ago`;
        return 'just now';
    }

    truncateContent(content, maxLength) {
        if (!content) return '';
        if (content.length <= maxLength) return content;
        return content.substring(0, maxLength) + '...';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    showError(message) {
        // Simple error display
        const errorDiv = document.createElement('div');
        errorDiv.className = 'feed-error';
        errorDiv.textContent = message;
        document.getElementById('posts-container')?.appendChild(errorDiv);
    }
}

// Initialize feed manager when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.feedManager = new FeedManager();
});

