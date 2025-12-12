// TalentScout AI - Frontend JavaScript (Modern Glassmorphic Edition)

const API_BASE_URL = window.location.origin;
let sessionId = null;
let currentStage = 'greeting';

// DOM Elements (initialized as null, will be set on DOMContentLoaded)
let messagesContainer = null;
let userInput = null;
let sendBtn = null;
let closeBtn = null;

// Profile elements
let profileName = null;
let profileEmail = null;
let profilePhone = null;
let profileExperience = null;
let profilePosition = null;
let profileLocation = null;
let profileTech = null;

// Status icons
let statusName = null;
let statusEmail = null;
let statusPhone = null;
let statusExperience = null;
let statusPosition = null;
let statusLocation = null;
let statusTech = null;

// Progress elements
let progressFill = null;
let progressText = null;
let stageText = null;

// Initialize DOM elements
function initializeDOMElements() {
    messagesContainer = document.getElementById('messages');
    userInput = document.getElementById('userInput');
    sendBtn = document.getElementById('sendBtn');
    closeBtn = document.getElementById('closeBtn');
    
    profileName = document.getElementById('profile-name');
    profileEmail = document.getElementById('profile-email');
    profilePhone = document.getElementById('profile-phone');
    profileExperience = document.getElementById('profile-experience');
    profilePosition = document.getElementById('profile-position');
    profileLocation = document.getElementById('profile-location');
    profileTech = document.getElementById('profile-tech');
    
    statusName = document.getElementById('status-name');
    statusEmail = document.getElementById('status-email');
    statusPhone = document.getElementById('status-phone');
    statusExperience = document.getElementById('status-experience');
    statusPosition = document.getElementById('status-position');
    statusLocation = document.getElementById('status-location');
    statusTech = document.getElementById('status-tech');
    
    progressFill = document.getElementById('progress-fill');
    progressText = document.getElementById('progress-text');
    stageText = document.getElementById('stage-text');
    
    // Add event listeners only after elements are initialized
    if (userInput) {
        userInput.addEventListener('input', handleUserInputChange);
        userInput.addEventListener('keydown', handleUserInputKeyDown);
    }
    if (sendBtn) {
        sendBtn.addEventListener('click', sendMessage);
    }
    if (closeBtn) {
        closeBtn.addEventListener('click', closeSession);
    }
}

// Handle user input change
function handleUserInputChange() {
    this.style.height = 'auto';
    const maxHeight = parseInt(getComputedStyle(this).lineHeight) * 4 + 32;
    this.style.height = Math.min(this.scrollHeight, maxHeight) + 'px';
    
    if (this.value === '') {
        this.style.height = 'auto';
    }
}

// Handle user input key down
function handleUserInputKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

// Initialize session on page load
async function initSession() {
    const savedSessionId = localStorage.getItem('talentScoutSessionId');
    
    if (savedSessionId) {
        console.log('Found saved session:', savedSessionId);
        try {
            await restoreSession(savedSessionId);
        } catch (error) {
            console.warn('Could not restore session, creating new one:', error);
            localStorage.removeItem('talentScoutSessionId');
            await createSession();
        }
    } else {
        await createSession();
    }
}

// Wait for DOM to be fully loaded before initializing
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
        initializeDOMElements();
        initSession();
    });
} else {
    // DOM is already loaded (e.g., script was deferred)
    initializeDOMElements();
    initSession();
}

// Restore existing session
async function restoreSession(id) {
    const response = await fetch(`${API_BASE_URL}/api/sessions/${id}`);
    
    if (response.status === 404) {
        console.warn(`Session ${id} not found (404). Server was restarted. Starting a new session...`);
        console.log('Failed to restore session from:', `${API_BASE_URL}/api/sessions/${id}`);
        localStorage.removeItem('talentScoutSessionId');
        await createSession();
        return;
    }
    
    if (!response.ok) {
        console.warn(`Session ${id} error (${response.status}). Starting a new session...`);
        console.log('Failed to restore session from:', `${API_BASE_URL}/api/sessions/${id}`);
        localStorage.removeItem('talentScoutSessionId');
        await createSession();
        return;
    }

    const data = await response.json();
    sessionId = data.session_id;
    currentStage = data.stage;
    
    console.log('Restoring session - Stage:', currentStage, 'Candidate Info:', data.candidate_info);
    
    messagesContainer.innerHTML = '';
    
    if (data.messages && data.messages.length > 0) {
        data.messages.forEach(msg => {
            const role = msg.role === 'assistant' ? 'bot' : 'user';
            if (role === 'user' || role === 'bot') {
                addMessage(role, msg.content);
            }
        });
    }

    updateProfile(data.candidate_info);
    updateStage(data.stage);
    await updateProgress();
    
    if (data.stage === 'closing') {
        userInput.disabled = true;
        sendBtn.disabled = true;
        closeBtn.disabled = true;
        addMessage('bot', 'Session restored (Completed)');
    } else {
        addMessage('bot', 'Session restored. You can continue chatting.');
    }
}

// Create new session
async function createSession() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/sessions`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_title: null })
        });

        if (!response.ok) throw new Error('Failed to create session');

        const data = await response.json();
        sessionId = data.session_id;
        currentStage = data.stage;
        
        localStorage.setItem('talentScoutSessionId', sessionId);
        addMessage('bot', data.greeting);
        updateStage(data.stage);
        
    } catch (error) {
        console.error('Error initializing session:', error);
        
        let errorMsg = '❌ Failed to start session.';
        
        if (error.message.includes('Failed to create session')) {
            errorMsg += ' The server is not responding.';
        } else if (error.name === 'TypeError' && error.message.includes('fetch')) {
            errorMsg += ' Cannot connect to server - make sure the backend is running on http://localhost:8000';
        } else if (error.message) {
            errorMsg += ` Error: ${error.message}`;
        }
        
        errorMsg += ' Please refresh the page and try again.';
        
        addMessage('bot', errorMsg);
        
        // Log debugging info
        console.log('Attempted to create session at:', `${API_BASE_URL}/api/sessions`);
        console.log('API_BASE_URL:', API_BASE_URL);
    }
}

// Render Quick Reply chips
function renderQuickReplies(options) {
    if (!messagesContainer || !userInput) return;
    
    const chipsContainer = document.createElement('div');
    chipsContainer.className = 'quick-replies';
    
    options.forEach(option => {
        const chip = document.createElement('button');
        chip.className = 'chip';
        chip.textContent = option.label;
        chip.onclick = () => {
            userInput.value = option.value;
            sendMessage();
            chipsContainer.remove();
        };
        chipsContainer.appendChild(chip);
    });
    
    messagesContainer.appendChild(chipsContainer);
    smoothScrollToBottom();
}

// Smooth scroll to bottom
function smoothScrollToBottom() {
    if (!messagesContainer) return;
    
    messagesContainer.scrollTo({
        top: messagesContainer.scrollHeight,
        behavior: 'smooth'
    });
}

// Add message to chat
function addMessage(role, content) {
    if (!messagesContainer) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'bot' ? '🤖' : '👤';

    const messageContent = document.createElement('div');
    messageContent.className = 'message-content';
    
    if (typeof marked !== 'undefined' && typeof DOMPurify !== 'undefined') {
        messageContent.innerHTML = DOMPurify.sanitize(marked.parse(content));
    } else {
        messageContent.textContent = content;
    }

    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    const links = messageContent.getElementsByTagName('a');
    for (let link of links) {
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
    }

    messageContent.appendChild(time);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(messageContent);

    messagesContainer.appendChild(messageDiv);
    smoothScrollToBottom();
    
    if (role === 'bot' && content.toLowerCase().includes('years of experience')) {
        renderQuickReplies([
            { label: 'Fresher', value: 'I am a fresher' },
            { label: '1-2 Years', value: '1-2 years of experience' },
            { label: '3-5 Years', value: '3-5 years of experience' },
            { label: '5+ Years', value: '5+ years of experience' }
        ]);
    }
}



// Show typing indicator with bouncing dots
function showTypingIndicator() {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    messageDiv.id = 'typing-indicator';

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '🤖';

    const typingDiv = document.createElement('div');
    typingDiv.className = 'typing-indicator';
    typingDiv.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(typingDiv);

    messagesContainer.appendChild(messageDiv);
    smoothScrollToBottom();
}

// Remove typing indicator
function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) indicator.remove();
}

// Send message
async function sendMessage() {
    if (!userInput || !sessionId) return;
    
    const message = userInput.value.trim();
    
    if (!message) return;

    const existingChips = document.querySelector('.quick-replies');
    if (existingChips) existingChips.remove();

    userInput.disabled = true;
    sendBtn.disabled = true;

    addMessage('user', message);
    userInput.value = '';
    userInput.style.height = 'auto';

    showTypingIndicator();

    try {
        const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}/message`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        });

        if (!response.ok) throw new Error('Failed to send message');

        const data = await response.json();

        removeTypingIndicator();
        addMessage('bot', data.response);

        currentStage = data.stage;
        
        updateProfile(data.candidate_info);
        updateStage(data.stage);
        await updateProgress();
        
        console.log('State synced - Stage:', currentStage, 'Candidate Info:', data.candidate_info);

    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator();
        
        // More detailed error message for debugging
        let errorMsg = '❌ Sorry, something went wrong.';
        
        if (error.message.includes('Failed to send message')) {
            errorMsg += ' The server seems to be down or unreachable.';
        } else if (error.name === 'TypeError' && error.message.includes('fetch')) {
            errorMsg += ' Network connection issue - check if the backend server is running.';
        } else if (error.message) {
            errorMsg += ` Error: ${error.message}`;
        }
        
        errorMsg += ' Please try again.';
        
        addMessage('bot', errorMsg);
        
        // Also log the fetch URL for debugging
        console.log('Attempted to fetch:', `${API_BASE_URL}/api/sessions/${sessionId}/message`);
        console.log('SessionId:', sessionId);
    } finally {
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();
    }
}

// Update status icon
function updateStatusIcon(statusElement, isFilled) {
    if (!statusElement) return;
    
    if (isFilled) {
        statusElement.textContent = '✓';
        statusElement.classList.remove('pending');
        statusElement.classList.add('complete');
    } else {
        statusElement.textContent = '○';
        statusElement.classList.remove('complete');
        statusElement.classList.add('pending');
    }
}

// Update profile display
function updateProfile(candidateInfo) {
    if (!candidateInfo) return;
    
    const updateField = (element, statusEl, value, placeholder = 'Waiting...') => {
        if (!element) return;
        
        if (value !== null && value !== undefined && value !== '') {
            element.textContent = value;
            element.classList.add('filled');
            element.classList.remove('empty');
            updateStatusIcon(statusEl, true);
        } else {
            element.textContent = placeholder;
            element.classList.add('empty');
            element.classList.remove('filled');
            updateStatusIcon(statusEl, false);
        }
    };

    updateField(profileName, statusName, candidateInfo.name);
    updateField(profileEmail, statusEmail, candidateInfo.email);
    updateField(profilePhone, statusPhone, candidateInfo.phone);
    
    if (candidateInfo.experience_years !== null && candidateInfo.experience_years !== undefined) {
        if (candidateInfo.experience_years === 0) {
            updateField(profileExperience, statusExperience, 'Fresher (0 years)');
        } else {
            updateField(profileExperience, statusExperience, `${candidateInfo.experience_years} years`);
        }
    } else {
        updateField(profileExperience, statusExperience, null);
    }
    
    updateField(profilePosition, statusPosition, candidateInfo.position);
    updateField(profileLocation, statusLocation, candidateInfo.location);
    
    if (candidateInfo.tech_stack && candidateInfo.tech_stack.length > 0) {
        profileTech.innerHTML = '';
        profileTech.classList.remove('empty');
        profileTech.classList.add('filled');
        
        const tagsContainer = document.createElement('div');
        tagsContainer.className = 'tech-tags';
        
        candidateInfo.tech_stack.forEach(tech => {
            const tag = document.createElement('span');
            tag.className = 'tech-tag';
            tag.textContent = tech;
            tagsContainer.appendChild(tag);
        });
        
        profileTech.appendChild(tagsContainer);
        updateStatusIcon(statusTech, true);
    } else {
        profileTech.innerHTML = 'Waiting...';
        profileTech.classList.add('empty');
        profileTech.classList.remove('filled');
        updateStatusIcon(statusTech, false);
    }
}

// Update progress bar
async function updateProgress() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}/progress`);
        
        if (!response.ok) return;

        const data = await response.json();
        
        const percentage = data.progress_percentage;
        if (progressFill) progressFill.style.width = `${percentage}%`;
        if (progressText) progressText.textContent = `${percentage}% complete`;

    } catch (error) {
        console.error('Error updating progress:', error);
    }
}

// Update stage display
function updateStage(stage) {
    currentStage = stage;
    
    const stageNames = {
        'greeting': '👋 Welcome',
        'collect_info': '📝 Phase 1: Information Collection',
        'technical_assessment': '💻 Phase 2: Technical Assessment',
        'closing': '✅ Session Complete'
    };
    
    if (stageText) {
        stageText.textContent = stageNames[stage] || stage;
    }
}

// Close session
async function closeSession() {
    if (!sessionId) return;

    if (!confirm('Are you sure you want to end this session?')) return;

    try {
        const response = await fetch(`${API_BASE_URL}/api/sessions/${sessionId}/close`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!response.ok) throw new Error('Failed to close session');

        const data = await response.json();
        
        addMessage('bot', '✅ ' + data.message);
        addMessage('bot', 'Thank you for your time! You can close this window now.');
        
        localStorage.removeItem('talentScoutSessionId');
        
        if (userInput) userInput.disabled = true;
        if (sendBtn) sendBtn.disabled = true;
        if (closeBtn) closeBtn.disabled = true;
        
        updateStage('closing');

    } catch (error) {
        console.error('Error closing session:', error);
        addMessage('bot', '❌ Failed to close session properly.');
    }
}
