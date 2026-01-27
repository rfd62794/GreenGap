# 🌱 GreenGap

> **A Micro-Succession Simulation Project**
> *Explore how biology overcomes a hostile environment through mechanical progression.*

![License](https://img.shields.io/badge/license-MIT-green) ![Status](https://img.shields.io/badge/status-prototype-blue)

GreenGap is an ecological simulation game that turns the learning curve into gameplay. Instead of a free-form sandbox, it uses **"Mechanical Gating"** to teach players the rules of moisture diffusion and ecological succession through staged puzzles.

## 🎮 The Concept: Mechanical Gating

The core philosophy is **"Functional Clarity"**. The environment is a puzzle, and plant genetics are the keys.

| Stage | The Challenge | The Mechanic | The Lesson |
|-------|---------------|--------------|------------|
| **1. Conductivity** | Water fades quickly. Reach the target. | **Moisture Diffusion** | You learn that water is finite and decays over distance. |
| **2. The Breach** | An Obsidian wall blocks the path. | **Terrain Modification** | You learn that **Lichen** can drill through rock to create Soil. |
| **3. The Siphon** | The goal is too far for one plant. | **Ecological Succession** | You learn to chain **Ferns** (which create Loam) to extend the water's reach. |

## 🚀 Quick Start

### 1. Requirements
*   Python 3.10+
*   `pip`

### 2. Run the Simulation
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Launch the game
python run_game.py
```

Open your browser to: **[http://localhost:8000](http://localhost:8000)**

## 🛠 Tech Stack

*   **Backend**: Python (FastAPI, NumPy) - Handles the physics simulation and 20x20 grid state.
*   **Frontend**: Vanilla JS / CSS - Visualizes the grid with a clean, dark-mode UI.
*   **Architecture**: "Hint-Based" AI logic decoupled from the rendering layer.

## 🧪 Simulation Rules

*   **Water Source**: A 2x2 "Well" at (0,0) provides infinite moisture.
*   **Decay**: Moisture decays by **0.70x** per tile on Rock/Soil.
*   **Loam**: Decays by only **0.95x**, allowing water to travel much further.
*   **Succession**:
    1.  **Lichen** (Pioneer): Survives on Rock, dies to create Soil.
    2.  **Fern** (Stabilizer): Grows on Soil, dies to create Loam.

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📦 Release Notes: v1.0 "The Xylem Update"

The first official release of GreenGap marks the transition from a physics sandbox to a structured ecological puzzle game.

### Features
-   **3-Stage Campaign**: From basic conductivity to "The Siphon" - a complex pathfinding challenge.
-   **Mechanical Gating**: Progress is locked behind mastery of specific mechanics (e.g., Soil Creation).
-   **Organic Matter**: A "Hidden Depth" mechanic where dead Lichen buffs future growth.
-   **Efficiency Metrics**: Real-time "Max Reach" tracking to visualize your bio-circuit.

### Technical Highlights
-   **Correctness Verified**: Balance regression tests ensure the Obsidian Wall is mathematically unreachable without biological intervention (0.70 decay).
-   **Headless Runner**: Automated CLI agent for verifying solvability at high speed.
-   **Architecture**: Strict separation of Physics (Engine) and Biology (Strategy Pattern), fully documented in `docs/ARCHITECTURE.md`.

## 🏗 Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for a deep dive into the Engine/View separation.

---
*Created as a Professional Demo Project to explore Agentic AI Coding and Game Design concepts.*
