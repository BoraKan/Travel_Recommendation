/**
 * Travel AI Assistant - Frontend Application
 * COMP 450 - Artificial Intelligence Project
 */

// =============================================================================
// State Management
// =============================================================================

const state = {
    filters: {
        categories: [],
        seasons: [],
        climates: [],
        budgets: []
    },
    filterOptions: {
        categories: [],
        seasons: [],
        climates: [],
        budgets: []
    },
    isLoading: false,
    chatHistory: []
};

// =============================================================================
// DOM Elements
// =============================================================================

const elements = {
    chatMessages: document.getElementById('chat-messages'),
    chatInput: document.getElementById('chat-input'),
    sendBtn: document.getElementById('send-btn'),
    loadingOverlay: document.getElementById('loading-overlay'),
    categoryFilters: document.getElementById('category-filters'),
    seasonFilters: document.getElementById('season-filters'),
    climateFilters: document.getElementById('climate-filters'),
    budgetFilters: document.getElementById('budget-filters'),
    activeFilters: document.getElementById('active-filters'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toast-message')
};

// =============================================================================
// Toast Notifications
// =============================================================================

function showToast(message, duration = 3000) {
    elements.toastMessage.textContent = message;
    elements.toast.classList.add('show');

    setTimeout(() => {
        elements.toast.classList.remove('show');
    }, duration);
}

// =============================================================================
// API Functions
// =============================================================================

// 🔧 COLAB API URL - Your ngrok tunnel URL
const COLAB_API_URL = 'https://efren-benedictory-indefinately.ngrok-free.dev';
const API_BASE = COLAB_API_URL;

async function fetchFilters() {
    try {
        const response = await fetch(`${API_BASE}/api/filters`, {
            headers: {
                'ngrok-skip-browser-warning': 'true'
            }
        });
        if (!response.ok) throw new Error('Failed to fetch filters');
        const data = await response.json();
        
        // Map Colab API format to frontend format
        return {
            categories: data.categories || [],
            seasons: data.seasons || [],
            climates: data.weather_types || [],
            budgets: data.budget_levels || []
        };
    } catch (error) {
        console.error('Error fetching filters:', error);
        return null;
    }
}

async function sendChatMessage(message, filters) {
    // Build request for Colab API
    const payload = {
        user_id: Math.floor(Math.random() * 500),
        category: filters.categories?.[0] || null,
        season: filters.seasons?.[0] || 'summer',
        weather: filters.climates?.[0] || 'sunny',
        budget: filters.budgets?.[0] || 'moderate',
        num_recommendations: 5
    };

    // Map climate/weather types
    const climateToWeather = {
        'cold': 'cold',
        'mild': 'mild',
        'sunny': 'sunny',
        'hot': 'hot',
        'rainy': 'rainy',
        'tropical': 'tropical'
    };
    if (filters.climates?.[0]) {
        payload.weather = climateToWeather[filters.climates[0]] || filters.climates[0];
    }

    const response = await fetch(`${API_BASE}/api/recommend`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'ngrok-skip-browser-warning': 'true'
        },
        body: JSON.stringify(payload)
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to send message');
    }

    const data = await response.json();
    
    // Convert Colab API response to expected format
    let responseText = '';
    
    if (data.recommendations && data.recommendations.length > 0) {
        responseText = '**🌍 Top Recommendations:**\n\n';
        data.recommendations.forEach((rec, i) => {
            responseText += `${i + 1}. **${rec.name}** (${rec.category})\n`;
            responseText += `   Score: ${rec.score} | ${rec.explanation}\n\n`;
        });
    }
    
    if (data.ai_description) {
        responseText += '\n---\n\n**✨ AI Travel Guide:**\n\n' + data.ai_description;
    }
    
    if (data.trip_summary) {
        responseText += '\n\n---\n\n**📋 Trip Summary:**\n\n' + data.trip_summary;
    }

    return {
        response: responseText || 'No recommendations found. Try different filters!',
        recommended_cities: data.recommendations,
        llm_used: !!data.ai_description
    };
}

async function resetChatAPI() {
    try {
        await fetch(`${API_BASE}/api/chat/reset`, { 
            method: 'POST',
            headers: {
                'ngrok-skip-browser-warning': 'true'
            }
        });
    } catch (error) {
        console.error('Error resetting chat:', error);
    }
}

// =============================================================================
// Filter Functions
// =============================================================================

function renderFilters() {
    const { categories, seasons, climates, budgets } = state.filterOptions;

    // Render category checkboxes
    elements.categoryFilters.innerHTML = categories.map(cat => `
        <label class="checkbox-item">
            <input type="checkbox" value="${cat}" onchange="toggleFilter('categories', '${cat}')">
            <label>${cat}</label>
        </label>
    `).join('');

    // Render season checkboxes
    elements.seasonFilters.innerHTML = seasons.map(season => `
        <label class="checkbox-item">
            <input type="checkbox" value="${season}" onchange="toggleFilter('seasons', '${season}')">
            <label>${season}</label>
        </label>
    `).join('');

    // Render climate checkboxes
    elements.climateFilters.innerHTML = climates.map(climate => `
        <label class="checkbox-item">
            <input type="checkbox" value="${climate}" onchange="toggleFilter('climates', '${climate}')">
            <label>${climate}</label>
        </label>
    `).join('');

    // Render budget checkboxes
    elements.budgetFilters.innerHTML = budgets.map(budget => `
        <label class="checkbox-item">
            <input type="checkbox" value="${budget}" onchange="toggleFilter('budgets', '${budget}')">
            <label>${budget}</label>
        </label>
    `).join('');
}

function toggleFilter(type, value) {
    const index = state.filters[type].indexOf(value);

    if (index === -1) {
        state.filters[type].push(value);
    } else {
        state.filters[type].splice(index, 1);
    }

    updateActiveFiltersDisplay();
}

function updateActiveFiltersDisplay() {
    const allFilters = [
        ...state.filters.categories.map(f => ({ type: 'categories', value: f })),
        ...state.filters.seasons.map(f => ({ type: 'seasons', value: f })),
        ...state.filters.climates.map(f => ({ type: 'climates', value: f })),
        ...state.filters.budgets.map(f => ({ type: 'budgets', value: f }))
    ];

    if (allFilters.length === 0) {
        elements.activeFilters.innerHTML = '';
        return;
    }

    elements.activeFilters.innerHTML = `
        <div class="active-filters-title">Active Filters:</div>
        <div class="filter-tags">
            ${allFilters.map(f => `
                <span class="filter-tag">
                    ${f.value}
                    <button onclick="removeFilter('${f.type}', '${f.value}')">&times;</button>
                </span>
            `).join('')}
        </div>
    `;
}

function removeFilter(type, value) {
    const index = state.filters[type].indexOf(value);
    if (index !== -1) {
        state.filters[type].splice(index, 1);
    }

    // Update checkbox state
    const checkboxes = document.querySelectorAll('.checkbox-group input[type="checkbox"]');
    checkboxes.forEach(cb => {
        if (cb.value === value) {
            cb.checked = false;
        }
    });

    updateActiveFiltersDisplay();
}

function clearAllFilters() {
    state.filters.categories = [];
    state.filters.seasons = [];
    state.filters.climates = [];
    state.filters.budgets = [];

    // Uncheck all checkboxes
    document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
    });

    updateActiveFiltersDisplay();
    showToast('All filters cleared');
}

// =============================================================================
// Chat Functions
// =============================================================================

function getWelcomeMessage() {
    return `
        <div class="message assistant-message">
            <div class="message-avatar">
                <i class="fas fa-robot"></i>
            </div>
            <div class="message-content">
                <p>Hello! I'm your AI travel assistant. I can help you discover amazing destinations around the world.</p>
                <p>You can use the filters on the left to narrow down your preferences, or just ask me anything about travel!</p>
                <div class="suggestions">
                    <p class="suggestions-title"><i class="fas fa-lightbulb"></i> Try asking:</p>
                    <button class="suggestion-chip" onclick="useSuggestion('Recommend beach destinations for summer')">
                        <i class="fas fa-umbrella-beach"></i> Beach destinations for summer
                    </button>
                    <button class="suggestion-chip" onclick="useSuggestion('What are the best historical cities in Europe?')">
                        <i class="fas fa-landmark"></i> Historical cities in Europe
                    </button>
                    <button class="suggestion-chip" onclick="useSuggestion('I want a budget-friendly nature trip')">
                        <i class="fas fa-tree"></i> Budget-friendly nature trip
                    </button>
                </div>
            </div>
        </div>
    `;
}

function addMessage(content, isUser = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user-message' : 'assistant-message'}`;

    const avatarIcon = isUser ? 'fa-user' : 'fa-robot';

    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas ${avatarIcon}"></i>
        </div>
        <div class="message-content">${formatMessage(content)}</div>
    `;

    elements.chatMessages.appendChild(messageDiv);
    scrollToBottom();

    // Store in history
    state.chatHistory.push({
        role: isUser ? 'user' : 'assistant',
        content: content,
        timestamp: new Date().toISOString()
    });
}

function formatMessage(content) {
    // Convert markdown-like formatting to HTML
    let formatted = content
        // Headers
        .replace(/^## (.*$)/gm, '<h4>$1</h4>')
        .replace(/^### (.*$)/gm, '<h5>$1</h5>')
        // Bold
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        // Line breaks
        .replace(/\n/g, '<br>')
        // Lists (simple)
        .replace(/^- (.+)$/gm, '<li>$1</li>')
        .replace(/^(\d+)\. (.+)$/gm, '<li>$2</li>');

    // Wrap consecutive li elements in ul
    formatted = formatted.replace(/(<li>.*?<\/li>)+/gs, match => `<ul>${match}</ul>`);

    // Clean up extra br tags around lists
    formatted = formatted.replace(/<br><ul>/g, '<ul>');
    formatted = formatted.replace(/<\/ul><br>/g, '</ul>');

    return formatted;
}

function scrollToBottom() {
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function showLoading(show) {
    state.isLoading = show;
    elements.loadingOverlay.classList.toggle('active', show);
    elements.sendBtn.disabled = show;
}

async function sendMessage() {
    const message = elements.chatInput.value.trim();

    if (!message || state.isLoading) return;

    // Add user message to chat
    addMessage(message, true);

    // Clear input
    elements.chatInput.value = '';
    elements.chatInput.style.height = 'auto';

    // Show loading
    showLoading(true);

    try {
        // Prepare filters (only include non-empty arrays)
        const filters = {};
        if (state.filters.categories.length > 0) {
            filters.categories = state.filters.categories;
        }
        if (state.filters.seasons.length > 0) {
            filters.seasons = state.filters.seasons;
        }
        if (state.filters.climates.length > 0) {
            filters.climates = state.filters.climates;
        }
        if (state.filters.budgets.length > 0) {
            filters.budgets = state.filters.budgets;
        }

        // Send to API
        const response = await sendChatMessage(message, filters);

        // Add AI response to chat
        addMessage(response.response);

    } catch (error) {
        console.error('Error:', error);
        addMessage('Sorry, I encountered an error. Please try again.');
    } finally {
        showLoading(false);
    }
}

function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function useSuggestion(text) {
    elements.chatInput.value = text;
    elements.chatInput.focus();
    sendMessage();
}

async function clearChat() {
    // Reset API conversation
    await resetChatAPI();

    // Clear UI
    elements.chatMessages.innerHTML = getWelcomeMessage();

    // Clear history
    state.chatHistory = [];

    showToast('Conversation cleared');
}

function exportChat() {
    if (state.chatHistory.length === 0) {
        showToast('No messages to export');
        return;
    }

    const chatText = state.chatHistory.map(msg => {
        const role = msg.role === 'user' ? 'You' : 'AI Assistant';
        const time = new Date(msg.timestamp).toLocaleString();
        return `[${time}] ${role}:\n${msg.content}\n`;
    }).join('\n---\n\n');

    const blob = new Blob([chatText], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `travel-chat-${new Date().toISOString().split('T')[0]}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showToast('Chat exported successfully');
}

// Auto-resize textarea
elements.chatInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

// =============================================================================
// Initialization
// =============================================================================

async function init() {
    console.log('Initializing Travel AI Assistant...');

    // Fetch filter options
    const filterOptions = await fetchFilters();

    if (filterOptions) {
        state.filterOptions = filterOptions;
        renderFilters();
        console.log('Filters loaded:', filterOptions);
    } else {
        console.error('Failed to load filters');
        // Use fallback options
        state.filterOptions = {
            categories: ['adventure', 'beach', 'city', 'historical', 'nature'],
            seasons: ['all-season', 'summer', 'winter'],
            climates: ['cold', 'mild', 'warm'],
            budgets: ['high', 'low', 'medium']
        };
        renderFilters();
    }

    // Focus on chat input
    elements.chatInput.focus();
}

// Start the app
document.addEventListener('DOMContentLoaded', init);
