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
    return GridState(
        tick=state["tick"],
        terrain=state["terrain"],
        moisture=state["moisture"],
        plants=[PlantInfo(**p) for p in state["plants"]],
    )


@app.post("/tick", response_model=TickResponse)
async def tick():
    """Advance the simulation by one tick."""
    if simulation is None:
        raise HTTPException(status_code=500, detail="Simulation not initialized")
    
    events = simulation.step()
    return TickResponse(tick=simulation.tick_count, events=events)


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
    from .plants import SPECIES_REGISTRY, get_species
    
    species_list = []
    for species_id in SPECIES_REGISTRY:
        s = get_species(species_id)
        species_list.append({
            "id": s.species_id,
            "name": s.name,
            "target_terrain": s.target_terrain,
            "growth_requirement": s.growth_requirement,
            "action_ticks": s.action_ticks,
        })
    return {"species": species_list}
