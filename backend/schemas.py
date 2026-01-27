"""
Pydantic models for API request/response schemas.
"""

from pydantic import BaseModel, Field
from typing import Optional, Any


class SeedRequest(BaseModel):
    """Request to place a seed at a specific location."""
    x: int = Field(..., ge=0, lt=20, description="X coordinate (0-19)")
    y: int = Field(..., ge=0, lt=20, description="Y coordinate (0-19)")
    species_id: str = Field(..., description="Species identifier (lichen, fern)")


class PlantInfo(BaseModel):
    """Information about a planted species."""
    species_id: str
    name: str
    age: int
    x: int
    y: int


class GridState(BaseModel):
    """Complete state of the simulation grid."""
    tick: int = Field(..., description="Current simulation tick")
    terrain: list[list[int]] = Field(..., description="20x20 terrain matrix")
    moisture: list[list[float]] = Field(..., description="20x20 moisture matrix")
    max_reach: int = Field(..., description="Furthest x-coordinate with moisture > 0.1")
    plants: list[PlantInfo] = Field(default_factory=list, description="Active plants")
    trial: Optional[dict] = Field(default=None, description="Current trial/stage state")


class TickResponse(BaseModel):
    """Response after advancing simulation."""
    tick: int
    events: list[str] = Field(default_factory=list, description="Events that occurred")
    stage_result: Optional[dict] = Field(default=None, description="Stage completion info")


class SeedResponse(BaseModel):
    """Response after placing a seed."""
    success: bool
    message: str
    x: Optional[int] = None
    y: Optional[int] = None

