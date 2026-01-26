# 🌱 GreenGap

A web-based "Micro-Succession" ecological simulation where player-placed genetics overcome a static, hostile environment.

## Quick Start

```powershell
# Install dependencies
pip install -r requirements.txt

# Start the backend server
python -m uvicorn backend.main:app --reload

# Open the frontend
start frontend\index.html
```

## Game Mechanics

| Element | Description |
|---------|-------------|
| **Well** | 2×2 water source at (0,0) with constant moisture |
| **Obsidian Wall** | Vertical barrier at x=10 blocking moisture flow |
| **Lichen** | Converts Rock → Soil (requires moisture > 0.1) |
| **Fern** | Converts Soil → Loam (requires moisture > 0.4) |

## Trials

1. **The Breach** - Get life to the East of the Obsidian Wall
2. **The Desert Oasis** - Extend moisture from well to (19,19)

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/state` | GET | Current grid state |
| `/tick` | POST | Advance simulation |
| `/seed` | POST | Place a seed |
| `/reset` | POST | Reset simulation |
| `/species` | GET | Available species |

## Tech Stack

- **Backend**: Python 3.12+ / FastAPI / NumPy
- **Frontend**: HTML / CSS / JavaScript
