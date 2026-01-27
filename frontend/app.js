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
let validTiles = []; // Valid placement tiles for ghosting
let tooltipEl = null; // Tooltip element

// DOM Elements
const grid = document.getElementById('grid');
const tickCountEl = document.getElementById('tick-count');
const plantCountEl = document.getElementById('plant-count');
const reachCountEl = document.getElementById('reach-count'); // New DOM element for reach count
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
        btn.addEventListener('click', async () => {
            document.querySelectorAll('.seed-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedSpecies = btn.dataset.species;
            await updateGhostingOverlay();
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
    const { tick, terrain, moisture, plants, trial } = state;

    // Update stats
    tickCountEl.textContent = tick;
    plantCountEl.textContent = plants.length;
    if (reachCountEl) reachCountEl.textContent = state.max_reach || 0;

    // Update trial/stage info
    if (trial) {
        updateTrialUI(trial);
    }

    // Check for victory (moisture reached the goal)
    // Goal is any cell past the wall, let's use (11, any) as breach indicator
    const goalX = 11;
    let victoryReached = false;
    for (let y = 0; y < 20; y++) {
        if (moisture[goalX][y] >= 0.1) {
            victoryReached = true;
            break;
        }
    }

    if (victoryReached && !window.victoryShown) {
        window.victoryShown = true;
        setTimeout(() => {
            showVictory({
                ticks: tick,
                plants: plants.length,
                soilCreated: terrain.flat().filter(t => t === 1).length,
                loamCreated: terrain.flat().filter(t => t === 2).length,
            });
        }, 500);
    }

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

        // Check for stage completion
        if (data.stage_result && data.stage_result.victory) {
            // Stop auto-tick if running
            if (autoTickInterval) {
                document.getElementById('auto-tick').click();
            }

            showVictory({
                ticks: simulationTick,
                plants: document.querySelectorAll('.has-plant').length,
                soilCreated: document.querySelectorAll('[data-terrain="1"]').length,
                loamCreated: document.querySelectorAll('[data-terrain="2"]').length,
                stage: data.stage_result.new_stage || (trial.current_stage + 1)
            }, data.stage_result);
        }
        else if (data.stage_result && data.stage_result.failure) {
            // Stop auto-tick if running
            if (autoTickInterval) {
                document.getElementById('auto-tick').click();
            }

            showFailure(data.stage_result);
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

/**
 * Update ghosting overlay to show valid placement tiles
 */
async function updateGhostingOverlay() {
    // Clear existing ghost classes
    grid.querySelectorAll('.cell').forEach(cell => {
        cell.classList.remove('ghost-valid', 'ghost-invalid');
    });

    if (!selectedSpecies) {
        validTiles = [];
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/valid_tiles/${selectedSpecies}`);
        const data = await response.json();
        validTiles = data.valid_tiles || [];

        // Apply ghost classes
        grid.querySelectorAll('.cell').forEach(cell => {
            const x = parseInt(cell.dataset.x);
            const y = parseInt(cell.dataset.y);
            const isValid = validTiles.some(t => t.x === x && t.y === y);
            cell.classList.add(isValid ? 'ghost-valid' : 'ghost-invalid');
        });
    } catch (error) {
        console.error('Failed to fetch valid tiles:', error);
    }
}

/**
 * Create and initialize tooltip element
 */
function initTooltip() {
    tooltipEl = document.createElement('div');
    tooltipEl.className = 'tile-tooltip';
    tooltipEl.style.display = 'none';
    document.body.appendChild(tooltipEl);

    // Add hover listeners to grid cells
    grid.querySelectorAll('.cell').forEach(cell => {
        cell.addEventListener('mouseenter', handleCellHover);
        cell.addEventListener('mouseleave', () => {
            tooltipEl.style.display = 'none';
        });
    });
}

/**
 * Handle cell hover for tooltip
 */
async function handleCellHover(e) {
    if (!selectedSpecies) return;

    const cell = e.target.closest('.cell');
    if (!cell) return;

    const x = parseInt(cell.dataset.x);
    const y = parseInt(cell.dataset.y);

    try {
        const response = await fetch(`${API_BASE}/tile/${x}/${y}/${selectedSpecies}`);
        const status = await response.json();

        tooltipEl.innerHTML = `
            <div class="tooltip-header hint-${status.hint || 'blocked'}">${status.terrain}</div>
            <div class="tooltip-row">
                <span>Moisture:</span>
                <span>${status.moisture?.toFixed(2) || '0.00'}</span>
            </div>
            <div class="tooltip-row">
                <span>Required:</span>
                <span>${status.moisture_requirement?.toFixed(1) || '?'}</span>
            </div>
            ${status.organic_matter ? `<div class="tooltip-row" style="color:var(--loam);"><span>Organic:</span><span>YES (-0.05 Req)</span></div>` : ''}
            ${status.has_plant ? `<div class="tooltip-row"><span>Plant:</span><span>${status.has_plant}</span></div>` : ''}
            <div class="tooltip-status hint-${status.hint || 'blocked'}">
                ${status.valid ? '✓' : '✗'} ${status.reason}
            </div>
        `;

        // Position tooltip near cursor
        const rect = cell.getBoundingClientRect();
        tooltipEl.style.left = `${rect.right + 10}px`;
        tooltipEl.style.top = `${rect.top}px`;
        tooltipEl.style.display = 'block';
    } catch (error) {
        console.error('Failed to fetch tile status:', error);
    }
}

// Initialize tooltip after grid is ready
setTimeout(initTooltip, 100);

/**
 * Update trial/stage UI elements
 */
function updateTrialUI(trial) {
    const titleEl = document.querySelector('.trial-title');
    const descEl = document.querySelector('.trial-desc');

    if (titleEl) titleEl.textContent = `Stage ${trial.current_stage}: ${trial.stage_name}`;
    if (descEl) descEl.textContent = trial.stage_description;

    // Lock/Unlock seeds
    document.querySelectorAll('.seed-btn').forEach(btn => {
        const species = btn.dataset.species;
        if (trial.unlocked_species.includes(species)) {
            btn.classList.remove('locked');
            btn.disabled = false;
        } else {
            btn.classList.add('locked');
            btn.disabled = true;
            if (btn.classList.contains('active')) {
                btn.classList.remove('active');
                selectedSpecies = null;
            }
        }
    });

    // UI Gating (Hide/Show elements)
    // Stage 1: Hide Stats, Hide Ghosting details
    // Stage 2: Reveal Ghosting
    // Stage 3: Reveal Stats
    const statsPanel = document.querySelector('.control-section:first-child');
    if (trial.current_stage < 3) {
        if (statsPanel) statsPanel.style.display = 'none';
    } else {
        if (statsPanel) statsPanel.style.display = 'block';
    }
}

/**
 * Show victory/stage complete screen
 */
function showVictory(stats, stageInfo) {
    const overlay = document.createElement('div');
    overlay.className = 'victory-overlay';

    const efficiency = Math.round((stats.soilCreated + stats.loamCreated * 2) / Math.max(stats.ticks, 1) * 100);
    const title = stageInfo ? `STAGE COMPLETE` : 'VICTORY';
    const message = stageInfo ? stageInfo.message : 'Simulation Goal Reached';
    const nextHint = stageInfo && stageInfo.next_hint ? `<div style="margin-top:16px; font-style:italic; color:#fff;">${stageInfo.next_hint}</div>` : '';

    overlay.innerHTML = `
        <div class="victory-card">
            <div class="victory-title">${title}</div>
            <div style="margin-bottom: 20px; color: var(--text-primary);">${message}</div>
            
            <div class="victory-stats">
                <div class="victory-stat">
                    <div class="victory-stat-value">${stats.ticks}</div>
                    <div class="victory-stat-label">Ticks</div>
                </div>
                <div class="victory-stat">
                    <div class="victory-stat-value">${stats.plants}</div>
                    <div class="victory-stat-label">Biomass</div>
                </div>
                <div class="victory-stat">
                    <div class="victory-stat-value">${stats.soilCreated}</div>
                    <div class="victory-stat-label">Soil Created</div>
                </div>
                <div class="victory-stat">
                    <div class="victory-stat-value">${stats.loamCreated}</div>
                    <div class="victory-stat-label">Loam Created</div>
                </div>
            </div>
            
            <div style="color: var(--accent); margin-bottom: 16px;">
                Water Efficiency: ${efficiency}%
            </div>
            ${nextHint}
            
            <button class="btn btn-primary victory-close" onclick="this.closest('.victory-overlay').remove(); window.victoryShown = false; reset();">
                Continue to Next Stage
            </button>
        </div>
    `;

    document.body.appendChild(overlay);
}

/**
 * Show failure modal
 */
function showFailure(stageResult) {
    const overlay = document.createElement('div');
    overlay.className = 'victory-overlay failure-overlay';

    overlay.innerHTML = `
        <div class="victory-card failure-card">
            <div class="victory-title failure-title">⚠ TRIAL FAILED ⚠</div>
            <div style="margin-bottom: 20px; color: var(--text-primary);">
                ${stageResult.message}
            </div>
            
            <div class="failure-hint">
                <div class="hint-label">HINT:</div>
                ${stageResult.hint}
            </div>
            
            <button class="btn btn-danger victory-close" onclick="this.closest('.victory-overlay').remove(); reset();">
                ↺ Try Again
            </button>
        </div>
    `;

    document.body.appendChild(overlay);
}

