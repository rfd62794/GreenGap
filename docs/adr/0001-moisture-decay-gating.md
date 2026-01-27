# ADR 001: Moisture Decay Gating (0.70)

## Status
Accepted

## Date
2026-01-26

## Context
GreenGap's core mechanic revolves around moisture diffusion from a central Well. We needed to balance the decay rate to create meaningful gameplay progression.
Initially, a decay rate of 0.75-0.80 allowed moisture to spread too far on basic Rock/Soil, trivializing the need for advanced plants.
The goal of Stage 2 (The Breach) and Stage 3 (The Siphon) is to force the player to build "biological circuits" using Loam, which has higher moisture retention.

## Decision
We set the base `moisture_decay_default` to **0.70**.
We set the `moisture_decay_loam` to **0.95**.

## Consequences
### Positive
- **Enforces Strategy**: Players *cannot* reach the Obsidian Wall in Stage 2 without using Ferns to create Loam.
- **Visualizes Xylem Logic**: The difference between 0.70 and 0.95 creates a visible "pumping" effect when Loam is established.
- **Linear Propagation**: We switched from `average` based diffusion to `max` based diffusion to allow moisture to travel in a "vein" (linear pipe) without diluting into empty space.

### Negative
- **Early Game Difficulty**: The drop-off is sharp. A decay of 0.70 means moisture reaches 0% within ~6 tiles on Rock.

- **Precision Issues**: Required implementing an `EPSILON` (1e-6) tolerance and a UI "rounding buffer" to prevent player frustration where 0.10 displayed on screen was actually 0.0999 internally.

## Implementation
- Defined in `config.yaml`.
- Enforced in `backend/engine.py` diffusion logic.
- Mitigated via `plants.py` growth logic (Epsilon).
