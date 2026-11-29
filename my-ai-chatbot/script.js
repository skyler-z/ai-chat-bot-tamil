/*
 * SYNC AI Assistant Frontend
 * Handles sending messages, receiving AI responses, and managing chat state.
 * Never exposes API keys or secrets to the client.
 */

(function() {
    // Configuration - these come from the HTML data attributes
    const CHAT_ENDPOINT = document.documentElement.dataset.chatEndpoint || '/api/chat';
    const WS_ENDPOINT = document.documentElement.dataset.wsEndpoint || null;

    // State
    let conversationHistory = [];
    let isSending = false;
    let reducedMotion = false;

    // DOM Elements
    const chatArea = document.getElementById('chatArea');
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.querySelector('.send-btn');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const newChatBtn = document.querySelector('.new-chat-btn');
    const thinkingIndicator = document.createElement('div');

    // Initialize
    function init() {
        // Check for reduced motion preference
        reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

        // Setup reduced motion media query listener
        window.matchMedia('(prefers-reduced-motion: reduce)').addListener(e => {
            reducedMotion = e.matches;
        });

        // Focus the input field
        messageInput.focus();

        // Add enter key handler (shift+enter for new line)
        messageInput.addEventListener('keydown', handleKeyDown);

        // Send button click
        sendBtn.addEventListener('click', sendMessage);

        // New chat button
        newChatBtn.addEventListener('click', newChat);

        // Handle window focus - return focus to input
        window.addEventListener('focus', () => messageInput.focus());
    }

    // Create thinking indicator
    function createThinkingIndicator() {
        thinkingIndicator.className = 'thinking-indicator';
        thinkingIndicator.innerHTML = `
            <div class="thinking-dots">
                <div class="thinking-dot active"></div>
                <div class="thinking-dot"></div>
                <div class="thinking-dot"></div>
            </div>
            <span>SYNC is thinking...</span>
        `;
        chatArea.appendChild(thinkingIndicator);
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: reducedMotion ? 'auto' : 'smooth'
        });
    }

    // Remove thinking indicator
    function removeThinkingIndicator() {
        if (thinkingIndicator.parentNode) {
            thinkingIndicator.parentNode.removeChild(thinkingIndicator);
        }
    }

    // Handle keyboard input
    function handleKeyDown(event) {
        // Shift+Enter = new line, Enter = send (without shift)
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    }

    // Show/hide loading spinner and thinking indicator
    function showLoading(show) {
        if (show) {
            loadingSpinner.style.display = 'flex';
            messageInput.disabled = true;
            sendBtn.disabled = true;
            sendBtn.classList.add('loading');
        } else {
            loadingSpinner.style.display = 'none';
            messageInput.disabled = false;
            sendBtn.disabled = false;
            sendBtn.classList.remove('loading');
        }
    }

    // Show thinking indicator
    function showThinking(show) {
        if (show) {
            createThinkingIndicator();
            showLoading(true);
        } else {
            removeThinkingIndicator();
            showLoading(false);
        }
    }

    // Send message to the backend
    async function sendMessage() {
        const text = messageInput.value.trim();

        if (!text || isSending) {
            if (!isSending) messageInput.focus();
            return;
        }

        // Clear input
        messageInput.value = '';
        messageInput.focus();

        // Display user message
        addMessage(text, 'user');

        // Add to conversation history
        conversationHistory.push({ role: 'user', content: text });

        // Show thinking indicator
        showThinking(true);

        isSending = true;
        sendBtn.disabled = true;
        sendBtn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="9" y1="9" x2="9.01" y2="9"/><line x1="15" y1="9" x2="15.01" y2="9"/></svg>';

        try {
            // Send to backend
            const response = await fetch(CHAT_ENDPOINT, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: text,
                    conversation_history: conversationHistory
                })
            });

            const data = await response.json();

            // Hide thinking indicator
            showThinking(false);

            if (data.success && data.response) {
                // Display AI response
                addMessage(data.response, 'assistant');
                conversationHistory.push({ role: 'assistant', content: data.response });
            } else {
                // Error handling
                addMessage(data.error || 'Sorry, I encountered an error. Please try again.', 'assistant');
            }
        } catch (error) {
            console.error('Chat error:', error);
            // Hide thinking indicator on error
            showThinking(false);
            addMessage('Network error. Please check your backend is running.', 'assistant');
        } finally {
            // Hide loading indicator
            showLoading(false);
            isSending = false;
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><polyline points="20 6 9 17 4 12"/></svg>';
            messageInput.focus();
        }
    }

    // Escape HTML special characters
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Add a message to the chat area
    function addMessage(content, role) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;

        // Format content - preserve newlines and basic formatting
        const formattedContent = formatMessageContent(content);

        messageDiv.innerHTML = `
            <div class="message-content">${formattedContent}</div>
            <div class="message-time"></div>
        `;

        chatArea.appendChild(messageDiv);

        // Auto-scroll to bottom
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: reducedMotion ? 'auto' : 'smooth'
        });
    }

    // Format message content for better readability
    function formatMessageContent(content) {
        if (!content) return '';

        // Convert newlines to <br>
        let formatted = content.replace(/\n/g, '<br>');

        // Basic formatting for bold, italic, code
        formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
        formatted = formatted.replace(/`(.*?)`/g, '<code>$1</code>');

        // Format lists
        formatted = formatted.replace(/^[\s-*+]\s+/gm, '<li>$&</li>');

        return formatted;
    }

    // New chat - reset everything
    function newChat() {
        conversationHistory = [];
        chatArea.innerHTML = '';

        // Create a welcome message
        const welcomeDiv = document.createElement('div');
        welcomeDiv.className = 'message assistant';
        welcomeDiv.innerHTML = `
            <div class="message-content">Welcome to SYNC! Start by sending a message.</div>
            <div class="message-time">Ready</div>
        `;
        chatArea.appendChild(welcomeDiv);

        // Remove any leftover thinking indicator
        removeThinkingIndicator();

        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: reducedMotion ? 'auto' : 'smooth'
        });
    }

    // Start when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // Expose globally for inline HTML onclick handlers
    window.sendMessage = sendMessage;
    window.newChat = newChat;
})();