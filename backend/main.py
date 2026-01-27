"""
FastAPI application for GreenGap ecological simulation.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .engine import Simulation
from .schemas import SeedRequest, GridState, TickResponse, SeedResponse, PlantInfo


# Global simulation instance
simulation: Simulation | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize simulation on startup."""
    global simulation
    simulation = Simulation()
    yield
    simulation = None


app = FastAPI(
    title="GreenGap",
    description="Ecological succession simulation API",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/state", response_model=GridState)
async def get_state():
    """Get the current state of the simulation grid."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    state = simulation.get_state()
    trial_state = simulation.trials.get_state()
    return GridState(
        tick=state["tick"],
        terrain=state["terrain"],
        moisture=state["moisture"],
        plants=[PlantInfo(**p) for p in state["plants"]],
        trial=trial_state,  # Include trial info
    )


@app.post("/tick", response_model=TickResponse)
async def tick():
    """Advance the simulation by one tick."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    events, stage_result = simulation.step()
    return TickResponse(
        tick=simulation.tick_count,
        events=events,
        stage_result=stage_result,
    )


@app.post("/seed", response_model=SeedResponse)
async def place_seed(request: SeedRequest):
    """Place a seed at the specified location."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    success, message = simulation.place_seed(request.x, request.y, request.species_id)
    return SeedResponse(
        success=success,
        message=message,
        x=request.x if success else None,
        y=request.y if success else None,
    )


@app.post("/reset")
async def reset():
    """Reset the simulation to initial state."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    simulation.reset()
    return {"message": "Simulation reset", "tick": simulation.tick_count}


@app.get("/species")
async def list_species():
    """List available plant species."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
        
    return [
        {
            "species_id": s.id,
            "name": s.name,
            "description": s.description,
            "cost": s.water_cost,
        }
        for s in simulation.registry.list_species()
    ]


# Serve static files (frontend)
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

# Mount frontend directory
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

@app.get("/")
async def read_root():
    return FileResponse(os.path.join(frontend_path, "index.html"))

    
    species_list = []
    for species_id in SPECIES_REGISTRY:
        s = get_species(species_id)
        species_list.append({
            "id": s.species_id,
            "name": s.name,
            "target_terrain": s.target_terrain,
            "growth_requirement": s.growth_requirement,
            "action_ticks": s.action_ticks,
            "tier": s.tier,
            "longevity": s.longevity,
        })
    return {"species": species_list}


@app.get("/tile/{x}/{y}/{species_id}")
async def get_tile_status(x: int, y: int, species_id: str):
    """
    Get detailed tile status for placement validation.
    Used by frontend for ghosting UI and tooltips.
    """
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    return simulation.get_tile_status(x, y, species_id)


@app.get("/valid_tiles/{species_id}")
async def get_valid_tiles(species_id: str):
    """
    Get all valid tiles for a species (for ghosting overlay).
    Returns list of {x, y, valid, reason} for each cell.
    """
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    valid_tiles = []
    for x in range(simulation.GRID_SIZE):
        for y in range(simulation.GRID_SIZE):
            status = simulation.get_tile_status(x, y, species_id)
            if status.get("valid"):
                valid_tiles.append({"x": x, "y": y})
    
    return {"species_id": species_id, "valid_tiles": valid_tiles}
