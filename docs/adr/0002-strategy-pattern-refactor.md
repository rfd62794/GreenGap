# ADR 002: Strategy Pattern Refactor

## Status
Accepted

## Date
2026-01-26

## Context
GreenGap's codebase was initially monolithic, with `engine.py` handling both physics (moisture diffusion) and biology (succession rules).
We needed to decouple the simulation logic to make it easier to add new plants, change balance, and test features in isolation.
Two refactor options were considered:
- **Option A (Full Strategy Pattern)**: Define abstract base classes, separate files per species, IoC container.
- **Option B (Minimal MVP Refactor)**: Keep species definitions as data structures with associated behavior functions.

## Decision
We chose **Option B (Minimal MVP Refactor)**.
This involves:
- Creating `backend/plants.py`.
- Defining Species as a `dataclass` with `on_mature()` and `on_expire()` methods.
- Keeping the Engine as the "World" that executes physics and calls into these methods via a `WorldView` protocol.

## Consequences
### Positive
- **Velocity**: Enabled rapid iteration on "Organic Matter" and "Lichen Buffs" without heavy boilerplate.
- **Simplicity**: Kept the file count low (`engine.py` + `plants.py` + `config.yaml`).
- **Testability**: Biology logic is isolated in pure functions/methods within `plants.py`.

### Negative
- **Scalability**: If we add 50+ plants, `plants.py` could become large.
- **Flexibility**: Complex multi-tile effects (like roots spreading underground) might require more engine hooks than `WorldView` exposes.

## Implementation
- Implemented `backend/plants.py` with `Species` dataclass.
- Engine uses `species.on_mature(world, x, y)` and `species.on_expire(world, x, y)`.
