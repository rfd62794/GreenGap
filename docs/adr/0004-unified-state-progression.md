# ADR 004: Unified State Progression (StageManager)

## Status
Accepted

## Date
2026-01-26

## Context
As GreenGap evolved from a single-stage simulation to a multi-stage puzzle game, we encountered "sticky" states where victory flags or environmental constants (like the Obsidian Wall) from previous trials persisted into new ones. We needed a centralized way to handle level transitions and state resets.

## Decision
We implemented a centralized `StageManager` (refactored from `TrialManager`) to oversee the progression loop. 
- **Stateful Management**: The manager tracks `current_stage` and `victory_shown`.
- **Explicit Reset**: A new `reset()` method in the backend clears the `victory_shown` flag and re-initializes the global simulation world (terrain, moisture, plants).
- **Frontend Integration**: The "Continue to Next Stage" button is now hooked to the simulation's reset endpoint, ensuring a clean transition.

## Consequences
### Positive
- **Deterministic Transitions**: Each stage starts with a fresh grid and correct environmental features (e.g., the Obsidian Wall is generated only when the `current_stage` is 2).
-  **Improved Flow**: Prevents the bug where a player could "win" Stage 2 instantly because the victory flag from Stage 1 hadn't been cleared.
-  **Scalability**: New stages can be added by simply adding a definition to `config.yaml` and a corresponding condition in `engine.reset()`.

### Negative
- **Destructive Reset**: Advancing a stage currently clears all previous biological progress (biomass). While appropriate for a puzzle format, it prevents a "continuous world" playstyle.

## Implementation
- `backend/trials.py`: Defines `StageManager`.
- `backend/engine.py`: Uses `StageManager` to gate terrain generation in `reset()`.
- `frontend/app.js`: Connects victory modal to `reset` API.
