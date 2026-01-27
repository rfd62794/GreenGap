"""
Plant species definitions for GreenGap ecological simulation.
Each plant is a state-machine with growth requirements and environmental effects.

Architecture: "Behavior as Data" pattern
- Physics (engine.py): Moisture diffusion, terrain state
- Biology (plants.py): What happens when plants tick/mature/expire
"""

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Protocol, Callable, Any


class TerrainType(IntEnum):
    """Terrain layer values."""
    ROCK = 0       # Hard rock - impermeable, only Lichen can grow
    SOIL = 1       # Cracked soil - created by Lichen, allows Ferns
    LOAM = 2       # Rich loam - created by Ferns, high moisture retention
    OBSIDIAN = 3   # Blocks all moisture flow


class WorldView(Protocol):
    """
    Abstraction for engine access. Plants interact through this interface.
    This allows testing without full simulation and keeps biology decoupled.
    """
    def get_terrain(self, x: int, y: int) -> TerrainType: ...
    def set_terrain(self, x: int, y: int, terrain: TerrainType) -> None: ...
    def get_moisture(self, x: int, y: int) -> float: ...
    def get_organic_matter(self, x: int, y: int) -> float: ...
    def add_organic_matter(self, x: int, y: int, amount: float) -> None: ...
    def has_plant(self, x: int, y: int) -> bool: ...
    def get_grid_size(self) -> int: ...


@dataclass
class Species:
    """Base class for plant species with behavior-as-data pattern."""
    name: str
    species_id: str
    target_terrain: TerrainType      # What terrain this plant grows on
    growth_requirement: float        # Minimum moisture to survive/grow
    action_ticks: int                # Ticks needed to trigger environmental change
    spread_rate: float               # Probability of spawning neighbor per tick
    result_terrain: TerrainType      # What terrain this plant creates
    tier: int = 1                    # Succession tier (higher can displace lower)
    longevity: int = 0               # Ticks after action before expiring (0=immortal)
    organic_deposit: float = 0.0     # Organic matter left when expiring
    
    # Runtime state
    age: int = field(default=0, repr=False)
    has_transformed: bool = field(default=False, repr=False)
    
    def can_grow(self, terrain: int, moisture: float, organic_matter: float = 0.0) -> bool:
        """
        Check if this plant can grow at the given location.
        Organic matter reduces moisture requirement (Lichen buff for Ferns).
        """
        # Epsilon for user-friendly float comparison (0.0999... should count as 0.1)
        EPSILON = 1e-6
        effective_requirement = max(0.05, self.growth_requirement - organic_matter) - EPSILON
        return terrain == self.target_terrain and moisture >= effective_requirement
    
    def can_survive(self, terrain: int, moisture: float, organic_matter: float = 0.0) -> bool:
        """Check if plant has enough moisture to survive."""
        # Special case: Lichen survives on Obsidian (breach mechanic)
        if self.species_id == "lichen" and terrain == 3: # TerrainType.OBSIDIAN
            return True
            
        EPSILON = 1e-6
        effective_requirement = max(0.05, self.growth_requirement - organic_matter) - EPSILON
        return moisture >= effective_requirement
    
    def can_displace(self, other: "Species") -> bool:
        """Check if this species can displace another (higher tier wins)."""
        return self.tier > other.tier
    
    def should_expire(self) -> bool:
        """Check if plant has lived past its longevity after transforming."""
        if not self.has_transformed or self.longevity == 0:
            return False
        return self.age >= (self.action_ticks + self.longevity)
    
    def tick(self) -> bool:
        """Advance plant age. Returns True if ready to transform terrain."""
        self.age += 1
        if self.age >= self.action_ticks and not self.has_transformed:
            self.has_transformed = True
            return True
        return False
    
    def on_mature(self, world: WorldView, x: int, y: int) -> list[str]:
        """
        Behavior when plant matures (reaches action_ticks).
        Override this to customize what happens when a plant "does its job."
        Returns list of event messages.
        """
        events = []
        current_terrain = world.get_terrain(x, y)
        
        # Default behavior: convert terrain
        if current_terrain == self.target_terrain or \
           (self.species_id == "lichen" and current_terrain == TerrainType.OBSIDIAN):
            world.set_terrain(x, y, self.result_terrain)
            events.append(
                f"{self.name} at ({x},{y}) transformed terrain to {TerrainType(self.result_terrain).name}"
            )
        
        return events
    
    def on_expire(self, world: WorldView, x: int, y: int) -> list[str]:
        """
        Behavior when plant expires (reaches longevity limit).
        Deposits organic matter to help next generation.
        """
        events = []
        
        if self.organic_deposit > 0:
            world.add_organic_matter(x, y, self.organic_deposit)
            events.append(
                f"{self.name} at ({x},{y}) decomposed, leaving organic matter"
            )
        else:
            events.append(
                f"{self.name} at ({x},{y}) completed its lifecycle"
            )
        
        return events


# Pre-defined species roster
def create_lichen() -> Species:
    """Arctic Lichen - The Pioneer.
    Converts Rock to Cracked Soil. Requires minimal moisture.
    Expires after completing its job, leaving organic matter for Ferns.
    """
    return Species(
        name="Arctic Lichen",
        species_id="lichen",
        target_terrain=TerrainType.ROCK,
        growth_requirement=0.1,
        action_ticks=3,
        spread_rate=0.1,
        result_terrain=TerrainType.SOIL,
        tier=1,               # Pioneer tier
        longevity=5,          # Expires 5 ticks after transforming
        organic_deposit=0.05, # Reduces moisture requirement for next plant
    )


def create_fern() -> Species:
    """Forest Fern - The Stabilizer.
    Converts Soil to Rich Loam. Requires higher moisture.
    Can displace Lichen to take over Soil tiles.
    """
    return Species(
        name="Forest Fern",
        species_id="fern",
        target_terrain=TerrainType.SOIL,
        growth_requirement=0.4,
        action_ticks=5,
        spread_rate=0.15,
        result_terrain=TerrainType.LOAM,
        tier=2,           # Stabilizer tier (can displace pioneers)
        longevity=0,      # Immortal (stays on loam)
    )


# Species registry
SPECIES_REGISTRY = {
    "lichen": create_lichen,
    "fern": create_fern,
}


def get_species(species_id: str) -> Species:
    """Factory function to create a species by ID."""
    if species_id not in SPECIES_REGISTRY:
        raise ValueError(f"Unknown species: {species_id}")
    return SPECIES_REGISTRY[species_id]()


def find_spread_target(
    world: WorldView,
    x: int,
    y: int,
    species: Species,
) -> tuple[int, int] | None:
    """
    Find a valid neighboring tile for plant spreading (DRY helper).
    Returns (x, y) of target or None if no valid target.
    """
    import random
    
    grid_size = world.get_grid_size()
    neighbors = []
    
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nx, ny = x + dx, y + dy
        if 0 <= nx < grid_size and 0 <= ny < grid_size:
            if not world.has_plant(nx, ny):
                terrain = world.get_terrain(nx, ny)
                moisture = world.get_moisture(nx, ny)
                organic = world.get_organic_matter(nx, ny)
                if species.can_grow(terrain, moisture, organic):
                    neighbors.append((nx, ny))
    
    if neighbors:
        return random.choice(neighbors)
    return None

