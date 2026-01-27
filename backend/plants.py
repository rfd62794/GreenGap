"""
Plant species definitions for GreenGap ecological simulation.
Each plant is a state-machine with growth requirements and environmental effects.
"""

from dataclasses import dataclass, field
from enum import IntEnum


class TerrainType(IntEnum):
    """Terrain layer values."""
    ROCK = 0       # Hard rock - impermeable, only Lichen can grow
    SOIL = 1       # Cracked soil - created by Lichen, allows Ferns
    LOAM = 2       # Rich loam - created by Ferns, high moisture retention
    OBSIDIAN = 3   # Blocks all moisture flow


@dataclass
class Species:
    """Base class for plant species."""
    name: str
    species_id: str
    target_terrain: TerrainType      # What terrain this plant grows on
    growth_requirement: float        # Minimum moisture to survive/grow
    action_ticks: int                # Ticks needed to trigger environmental change
    spread_rate: float               # Probability of spawning neighbor per tick
    result_terrain: TerrainType      # What terrain this plant creates
    tier: int = 1                    # Succession tier (higher can displace lower)
    longevity: int = 0               # Ticks after action before expiring (0=immortal)
    
    # Runtime state
    age: int = field(default=0, repr=False)
    has_transformed: bool = field(default=False, repr=False)  # Has completed its job
    
    def can_grow(self, terrain: int, moisture: float) -> bool:
        """Check if this plant can grow at the given location."""
        return terrain == self.target_terrain and moisture >= self.growth_requirement
    
    def can_survive(self, moisture: float) -> bool:
        """Check if plant has enough moisture to survive."""
        return moisture >= self.growth_requirement
    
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


# Pre-defined species roster
def create_lichen() -> Species:
    """Arctic Lichen - The Pioneer.
    Converts Rock to Cracked Soil. Requires minimal moisture.
    Expires after completing its job, making way for Ferns.
    """
    return Species(
        name="Arctic Lichen",
        species_id="lichen",
        target_terrain=TerrainType.ROCK,
        growth_requirement=0.1,
        action_ticks=3,
        spread_rate=0.1,
        result_terrain=TerrainType.SOIL,
        tier=1,           # Pioneer tier
        longevity=5,      # Expires 5 ticks after transforming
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
