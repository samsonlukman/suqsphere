/**
 * Real-time Chat System - Matching Mobile App MessagesScreen.js
 * Uses WebSocket for real-time messaging
 */

class ChatManager {
    constructor() {
        this.ws = null;
        this.conversationId = null;
        this.otherUserId = null;
        this.messages = [];
        this.page = 1;
        this.hasMoreMessages = true;
        this.isLoading = false;
        this.apiBaseUrl = window.location.origin;
        
        this.init();
    }

    init() {
        const container = document.getElementById('chat-messages-container');
        if (!container) return;
        
        this.otherUserId = container.dataset.userId;
        if (!this.otherUserId) return;
        
        this.loadConversation();
        this.setupMessageInput();
    }

    async loadConversation() {
        if (this.isLoading) return;
        
        this.isLoading = true;
        
        try {
            const response = await fetch(
                `${this.apiBaseUrl}/api/conversations/${this.otherUserId}/?page=${this.page}`,
                {
                    credentials: 'include',
                    headers: { 'Accept': 'application/json' }
                }
            );
            
            if (!response.ok) throw new Error('Failed to load conversation');
            
            const data = await response.json();
            this.conversationId = data.conversation_id;
            
            // Reverse messages for display (newest at bottom)
            const newMessages = data.results.reverse();
            
            if (this.page === 1) {
                this.messages = newMessages;
            } else {
                this.messages = [...newMessages, ...this.messages];
            }
            
            this.hasMoreMessages = !!data.next;
            this.renderMessages();
            this.connectWebSocket();
            this.scrollToBottom();
        } catch (error) {
            console.error('Error loading conversation:', error);
        } finally {
            this.isLoading = false;
        }
    }

    connectWebSocket() {
        if (!this.conversationId) return;
        
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/chat/${this.conversationId}/`;
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
        };
        
        this.ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            if (message.type === 'chat_message') {
                this.addMessage(message);
            }
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            // Attempt to reconnect after 3 seconds
            setTimeout(() => this.connectWebSocket(), 3000);
        };
    }

    setupMessageInput() {
        const input = document.getElementById('message-input');
        const sendBtn = document.getElementById('send-button');
        
        if (!input || !sendBtn) return;
        
        sendBtn.addEventListener('click', () => this.sendMessage());
        
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
    }

    async sendMessage() {
        const input = document.getElementById('message-input');
        const message = input.value.trim();
        
        if (!message || !this.ws || this.ws.readyState !== WebSocket.OPEN) return;
        
        // Add temporary message to UI
        const tempId = Date.now().toString();
        const tempMessage = {
            id: tempId,
            sender: { id: this.getCurrentUserId(), username: this.getCurrentUsername() },
            content: message,
            timestamp: new Date().toISOString(),
            temp: true
        };
        
        this.addMessage(tempMessage);
        input.value = '';
        this.scrollToBottom();
        
        // Send via WebSocket
        this.ws.send(JSON.stringify({
            message: message,
            temp_id: tempId
        }));
    }

    addMessage(message) {
        // Remove temporary message if exists
        this.messages = this.messages.filter(m => !(m.temp && m.content === message.content));
        
        // Add new message
        this.messages.push(message);
        this.renderMessages();
        this.scrollToBottom();
    }

    renderMessages() {
        const container = document.getElementById('chat-messages-container');
        if (!container) return;
        
        const currentUserId = this.getCurrentUserId();
        
        container.innerHTML = `
            <div class="chat-header">
                <button class="back-button" onclick="window.location.href='/chat/'">
                    <i class="fas fa-arrow-left"></i>
                </button>
                <div class="chat-user-info">
                    <span id="chat-username">Loading...</span>
                </div>
            </div>
            <div class="messages-list" id="messages-list">
                ${this.messages.map(msg => {
                    const isSender = msg.sender?.id == currentUserId;
                    const timestamp = this.formatTimestamp(msg.timestamp);
                    
                    return `
                        <div class="message-row ${isSender ? 'sender' : 'receiver'}">
                            ${!isSender ? `
                                <img src="${msg.sender?.profile_pics || '/media/post_image/nodp.jpg'}" 
                                     class="message-avatar" alt="Avatar">
                            ` : ''}
                            <div class="message-bubble ${isSender ? 'sender-bubble' : 'receiver-bubble'}">
                                <div class="message-content">${this.escapeHtml(msg.is_e2ee ? (msg.content || 'Encrypted message — open in the app') : msg.content)}</div>
                                <div class="message-time">${timestamp}</div>
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
            <div class="message-input-container">
                <input type="text" 
                       id="message-input" 
                       class="message-input" 
                       placeholder="Type a message...">
                <button id="send-button" class="send-button">
                    <i class="fas fa-paper-plane"></i>
                </button>
            </div>
        `;
        
        // Re-setup input handlers
        this.setupMessageInput();
    }

    scrollToBottom() {
        const messagesList = document.getElementById('messages-list');
        if (messagesList) {
            messagesList.scrollTop = messagesList.scrollHeight;
        }
    }

    formatTimestamp(timestamp) {
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now - date;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(minutes / 60);
        
        if (minutes < 1) return 'just now';
        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        
        return date.toLocaleDateString();
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    getCurrentUserId() {
        // Get from a data attribute or global variable
        return window.currentUserId || null;
    }

    getCurrentUsername() {
        return window.currentUsername || 'User';
    }
}

// Initialize chat manager when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.chatManager = new ChatManager();
});

