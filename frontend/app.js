/**
 * GreenGap - Frontend Application Logic
 * Handles grid rendering, API communication, and user interactions
 */

const API_BASE = 'http://localhost:8000';

// State
let selectedSpecies = null;
let autoTickInterval = null;
let eventLog = [];
let debugMode = false; // Debug mode shows moisture values

// DOM Elements
const grid = document.getElementById('grid');
const tickCountEl = document.getElementById('tick-count');
const plantCountEl = document.getElementById('plant-count');
const eventLogEl = document.getElementById('event-log');
const toastContainer = document.getElementById('toast-container');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initGrid();
    setupEventListeners();
    fetchState();
});

/**
 * Initialize the 20x20 grid
 */
function initGrid() {
    grid.innerHTML = '';
    for (let y = 0; y < 20; y++) {
        for (let x = 0; x < 20; x++) {
            const cell = document.createElement('div');
            cell.className = 'cell';
            cell.dataset.x = x;
            cell.dataset.y = y;
            cell.dataset.terrain = '0';
            cell.addEventListener('click', () => handleCellClick(x, y));
            grid.appendChild(cell);
        }
    }
}

/**
 * Set up UI event listeners
 */
function setupEventListeners() {
    // Seed selection buttons
    document.querySelectorAll('.seed-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.seed-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedSpecies = btn.dataset.species;
        });
    });

    // Action buttons
    document.getElementById('btn-tick').addEventListener('click', tick);
    document.getElementById('btn-reset').addEventListener('click', reset);

    // Auto-tick toggle
    document.getElementById('auto-tick').addEventListener('change', (e) => {
        if (e.target.checked) {
            autoTickInterval = setInterval(tick, 500);
        } else {
            clearInterval(autoTickInterval);
            autoTickInterval = null;
        }
    });

    // Debug mode toggle (keyboard shortcut: D)
    document.addEventListener('keydown', (e) => {
        if (e.key === 'd' || e.key === 'D') {
            debugMode = !debugMode;
            document.body.classList.toggle('debug-mode', debugMode);
            showToast(debugMode ? 'Debug mode ON' : 'Debug mode OFF', 'info');
            fetchState(); // Re-render with debug info
        }
    });
}

/**
 * Handle grid cell click
 */
async function handleCellClick(x, y) {
    if (!selectedSpecies) {
        showToast('Select a seed type first!', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/seed`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ x, y, species_id: selectedSpecies })
        });

        const data = await response.json();

        if (data.success) {
            showToast(data.message, 'success');
            fetchState();
        } else {
            showToast(data.message, 'error');
        }
    } catch (error) {
        showToast('Failed to connect to server', 'error');
        console.error('Seed error:', error);
    }
}

/**
 * Fetch and render current state
 */
async function fetchState() {
    try {
        const response = await fetch(`${API_BASE}/state`);
        const state = await response.json();
        renderState(state);
    } catch (error) {
        console.error('Failed to fetch state:', error);
    }
}

/**
 * Render the grid state
 */
function renderState(state) {
    const { tick, terrain, moisture, plants } = state;

    // Update stats
    tickCountEl.textContent = tick;
    plantCountEl.textContent = plants.length;

    // Build plant lookup
    const plantMap = {};
    plants.forEach(p => {
        plantMap[`${p.x},${p.y}`] = p;
    });

    // Update each cell
    const cells = grid.querySelectorAll('.cell');
    cells.forEach(cell => {
        const x = parseInt(cell.dataset.x);
        const y = parseInt(cell.dataset.y);

        // Terrain
        cell.dataset.terrain = terrain[x][y];

        // Moisture overlay
        const moistureValue = moisture[x][y];
        cell.style.setProperty('--moisture', moistureValue * 0.7);

        // Well indicator
        const isWell = (x < 2 && y < 2);
        cell.classList.toggle('is-well', isWell);

        // Plant marker
        const plant = plantMap[`${x},${y}`];
        cell.classList.remove('has-plant', 'plant-lichen', 'plant-fern');
        if (plant) {
            cell.classList.add('has-plant', `plant-${plant.species_id}`);
        }

        // Debug mode: show moisture value
        if (debugMode && moistureValue > 0.01) {
            cell.textContent = moistureValue.toFixed(2);
            cell.classList.add('debug-value');
        } else {
            cell.textContent = '';
            cell.classList.remove('debug-value');
        }
    });
}

/**
 * Advance simulation by one tick
 */
async function tick() {
    try {
        const response = await fetch(`${API_BASE}/tick`, { method: 'POST' });
        const data = await response.json();

        // Add events to log
        if (data.events && data.events.length > 0) {
            data.events.forEach(event => addEvent(event));
        }

        fetchState();
    } catch (error) {
        showToast('Failed to advance simulation', 'error');
        console.error('Tick error:', error);
    }
}

/**
 * Reset simulation
 */
async function reset() {
    try {
        // Stop auto-tick
        if (autoTickInterval) {
            clearInterval(autoTickInterval);
            autoTickInterval = null;
            document.getElementById('auto-tick').checked = false;
        }

        await fetch(`${API_BASE}/reset`, { method: 'POST' });

        // Clear event log
        eventLog = [];
        eventLogEl.innerHTML = '<div class="event">Simulation reset</div>';

        showToast('Simulation reset', 'success');
        fetchState();
    } catch (error) {
        showToast('Failed to reset simulation', 'error');
        console.error('Reset error:', error);
    }
}

/**
 * Add event to log
 */
function addEvent(eventText) {
    eventLog.unshift(eventText);
    if (eventLog.length > 50) eventLog.pop();

    // Determine event type for styling
    let eventClass = '';
    if (eventText.includes('transformed')) eventClass = 'transform';
    else if (eventText.includes('died')) eventClass = 'death';
    else if (eventText.includes('spread')) eventClass = 'spread';

    const eventEl = document.createElement('div');
    eventEl.className = `event ${eventClass}`;
    eventEl.textContent = eventText;

    eventLogEl.insertBefore(eventEl, eventLogEl.firstChild);

    // Keep only last 20 events in DOM
    while (eventLogEl.children.length > 20) {
        eventLogEl.removeChild(eventLogEl.lastChild);
    }
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}
