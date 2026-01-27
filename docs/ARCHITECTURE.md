# System Architecture

## Core Philosophy: "Functional Clarity"

GreenGap is designed around the concept that **game mechanics are the tutorial**. The architecture mirrors this by strictly separating the **Physical World** (the problem) from the **Biological Solution** (the player's tools).

## High-Level Design

The application follows a specialized Model-View-Controller (MVC) pattern adapted for simulation:

```mermaid
graph TD
    User[Frontend UI] <--> API[FastAPI Interface]
    API <--> Engine[Simulation Engine]
    
    subgraph "Core Simulation"
        Engine --> Physics[Physics Layer]
        Engine --> Trials[Trial Manager]
        Engine --> Biology[Plant Registry]
    end
    
    Physics -->|Reads| Grid[NumPy Grid]
    Biology -->|Modifies| Grid
```

## Component Breakdown

### 1. The Engine (Backend)
Located in `backend/engine.py`.
-   **Responsibility**: Manages the "Truth" of the world.
-   **Technology**: NumPy.
-   **State**:
    -   `terrain`: Integer matrix (Rock, Soil, Loam).
    -   `moisture`: Float matrix (0.0 - 1.0).
    -   `organic_matter`: Float matrix (Succession resource).

### 2. Biology as Data (Plants)
Located in `backend/plants.py`.
-   **Pattern**: Strategy / Registry.
-   **Concept**: Plants are defined by their *requirements* and *effects*, not hardcoded logic in the engine loop.
-   **Example**: "Lichen" is defined as `{ target: ROCK, result: SOIL }`.

### 3. Mechanical Gating (Trials)
Located in `backend/trials.py`.
-   **Responsibility**: Enforces the learning curve.
-   **Logic**: Monitors simulation state to detect "Victory Conditions" (e.g., Moisture > 0.1 at x=5).
-   **Gating**: Dynamically unlocks species (Lichen -> Fern) only when the player proves mastery of the previous mechanic.

## Data Flow

1.  **Tick**: Frontend requests `/tick`.
2.  **Physics**: Engine calculates diffusion (`moisture *= decay`).
3.  **Biology**: Engine iterates active plants. Each plant checks `WorldView` context to decide actions (Die, Spread, Transform).
4.  **Trials**: TrialManager checks if `Goal` is met.
5.  **Response**: Returns Grid State + optional `StageResult` (Victory/Failure).

## Future Scalability
This architecture allows adding new species (e.g., Trees, Moss) solely by updating `config.yaml` and the `plants.py` registry, without modifying the core `engine.py` loop.
