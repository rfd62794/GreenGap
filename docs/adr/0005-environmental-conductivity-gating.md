# ADR 005: Environmental Conductivity Gating

## Status
Accepted

## Date
2026-01-26

## Context
With the shift to `MAX` diffusion (see ADR 001), moisture spread on bare rock became too efficient, allowing players to reach the Obsidian Wall (x=10) without engaging with the intended "Succession" mechanics (Lichen -> Soil -> Fern -> Loam). The game lost its strategic challenge in the early phases.

## Decision
We implemented a **3-Tier Decay Logic** to strictly gate progression based on terrain conductivity:
1.  **Rock (0.50)**: Harsh. Moisture reaches ~4 tiles. Forces immediate use of Lichen.
2.  **Soil (0.70)**: Moderate. Reach extends to ~8 tiles. Serves as a bridge.
3.  **Loam (0.95)**: Excellent. "Super-conductor". Reaches map edges (endgame tool).

## Consequences
### Positive
- **Restores Challenge**: Players can no longer "brute force" the moisture spread on rock. They must terraform to extend the Well's reach.
-  **Mechanical Identity**: Solidifies the "Xylem Circuit" philosophy—biology is the only way to overcome the physics of decay.
-  **Strategic Depth**: Players must manage their biomass (succession) to create efficient "veins" of high-conductivity Loam.

### Negative
- **Strictness**: The harsh 0.50 decay on rock leaves very little room for error in Stage 1, potentially increasing the tutorial's difficulty floor.

## Implementation
- Added `moisture_decay_rock` and `moisture_decay_soil` to `config.yaml`.
- Refactored `backend/engine.py` diffusion algorithm to select decay rates based on the `TerrainType` of each individual cell.
