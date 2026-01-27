"""
Core simulation engine for GreenGap.
Manages terrain, moisture diffusion, and plant lifecycle using NumPy.
"""

import numpy as np
from typing import Optional
import random

from .plants import Species, TerrainType, get_species, SPECIES_REGISTRY
from .config import get_config, Config
from .trials import StageManager


class Simulation:
    """
    20x20 ecological simulation with moisture diffusion and plant growth.
    """
    
    def __init__(self, config: Config | None = None):
        """Initialize simulation with optional config override."""
        self.config = config or get_config()
        self._load_config()
        self.reset()

    def _load_config(self):
        """Load parameters from config."""
        sim = self.config.simulation
        self.GRID_SIZE = sim.grid_size
        self.WELL_POSITION = sim.well_position
        self.WELL_SIZE = sim.well_size
        self.OBSIDIAN_X = sim.obsidian_wall_x
        self.ROCK_DECAY = sim.moisture_decay_rock
        self.SOIL_DECAY = sim.moisture_decay_soil
        self.LOAM_DECAY = sim.moisture_decay_loam
        self.ANALYTICS_INTERVAL = sim.analytics_interval

        # Analytics tracking
        self.analytics_log: list[dict] = []
        
        # Stage Manager for game progression
        self.trials = StageManager.from_config(self.config.raw_config)

        # Inject config values into plant species (Strategy Pattern bridge)
        # This ensures plants.py defaults are overridden by config.yaml
        from .plants import SPECIES_REGISTRY, get_species
        
        # Helper to create configured factory
        def create_configured_factory(original_factory, config_data):
            def factory():
                species = original_factory()
                # Override with config values (SpeciesConfig is a dataclass)
                species.growth_requirement = config_data.moisture_requirement
                species.action_ticks = config_data.action_ticks
                species.spread_rate = config_data.spread_rate
                return species
            return factory

        # Apply overrides
        if hasattr(self.config, "species"):
            for species_id, data in self.config.species.items():
                if species_id in SPECIES_REGISTRY:
                    original_factory = SPECIES_REGISTRY[species_id]
                    SPECIES_REGISTRY[species_id] = create_configured_factory(original_factory, data)

    
    def reset(self):
        """Reset simulation to initial state."""
        self.tick_count = 0
        self.trials.reset()
        
        # Layer A: Terrain (int matrix)
        # 0=Rock, 1=Soil, 2=Loam, 3=Obsidian
        self.terrain = np.zeros((self.GRID_SIZE, self.GRID_SIZE), dtype=np.int32)
        
        if self.trials.current_stage == 3:
            # Stage 3: The Siphon (5x5 Obsidian Block in center)
            # Center at (10,10), size 5 -> range 8-12
            for x in range(8, 13):
                for y in range(8, 13):
                    self.terrain[x, y] = TerrainType.OBSIDIAN
        elif self.trials.current_stage == 2:
            # Stage 2: The Breach (Obsidian Wall at x=10)
            self.terrain[self.OBSIDIAN_X, :] = TerrainType.OBSIDIAN
        # Stage 1: No wall (Open field for tutorial)
        
        # Layer B: Moisture (float matrix)
        self.moisture = np.zeros((self.GRID_SIZE, self.GRID_SIZE), dtype=np.float64)
        
        # Layer C: Organic Matter (float matrix) - Lichen buff for Ferns
        self.organic_matter = np.zeros((self.GRID_SIZE, self.GRID_SIZE), dtype=np.float64)
        
        # Set initial well moisture
        self._fill_well()
        
        # Plants dictionary: (x, y) -> Species object
        self.plants: dict[tuple[int, int], Species] = {}
        
        # Event log for the current tick
        self.events: list[str] = []
    
    def _fill_well(self):
        """Maintain constant moisture at the well."""
        for dx in range(self.WELL_SIZE):
            for dy in range(self.WELL_SIZE):
                x, y = self.WELL_POSITION[0] + dx, self.WELL_POSITION[1] + dy
                if 0 <= x < self.GRID_SIZE and 0 <= y < self.GRID_SIZE:
                    self.moisture[x, y] = 1.0
    
    # WorldView protocol implementation (for plant biology decoupling)
    def get_terrain(self, x: int, y: int) -> TerrainType:
        return TerrainType(self.terrain[x, y])
    
    def set_terrain(self, x: int, y: int, terrain: TerrainType) -> None:
        self.terrain[x, y] = terrain
    
    def get_moisture(self, x: int, y: int) -> float:
        return float(self.moisture[x, y])
    
    def get_organic_matter(self, x: int, y: int) -> float:
        return float(self.organic_matter[x, y])
    
    def add_organic_matter(self, x: int, y: int, amount: float) -> None:
        self.organic_matter[x, y] = min(0.2, self.organic_matter[x, y] + amount)  # Cap at 0.2
    
    def has_plant(self, x: int, y: int) -> bool:
        return (x, y) in self.plants
    
    def get_grid_size(self) -> int:
        return self.GRID_SIZE
    
    def _diffuse_moisture(self):
        """
        Spread moisture using a diffusion algorithm.
        Moisture flows from high to low, blocked by Obsidian.
        """
        new_moisture = np.zeros_like(self.moisture)
        
        # Diffusion kernel: average of neighbors with decay
        for x in range(self.GRID_SIZE):
            for y in range(self.GRID_SIZE):
                # Skip obsidian - it blocks moisture entirely
                if self.terrain[x, y] == TerrainType.OBSIDIAN:
                    new_moisture[x, y] = 0.0
                    continue
                
                # Gather moisture from neighbors
                neighbor_moisture = []
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.GRID_SIZE and 0 <= ny < self.GRID_SIZE:
                        # Don't receive moisture through obsidian
                        if self.terrain[nx, ny] != TerrainType.OBSIDIAN:
                            neighbor_moisture.append(self.moisture[nx, ny])
                
                # Calculate new moisture value
                if neighbor_moisture:
                    # Decay factor depends on terrain type
                    if self.terrain[x, y] == TerrainType.LOAM:
                        decay = self.LOAM_DECAY
                    elif self.terrain[x, y] == TerrainType.SOIL:
                        decay = self.SOIL_DECAY
                    else:
                        decay = self.ROCK_DECAY
                    
                    # New moisture = max of (current decayed, max neighbor decayed)
                    # Use MAX to allow linear flow (piping), not AVG (dilution)
                    max_neighbor = max(neighbor_moisture)
                    current_decayed = self.moisture[x, y] * decay
                    neighbor_contribution = max_neighbor * decay
                    
                    new_moisture[x, y] = max(current_decayed, neighbor_contribution)
                else:
                    new_moisture[x, y] = self.moisture[x, y] * self.STANDARD_DECAY
        
        self.moisture = new_moisture
        
        # Always refill the well
        self._fill_well()
    
    def _process_plants(self):
        """
        Process plant lifecycle: growth, death, terrain transformation.
        Biology is now decoupled - plants define their own behaviors.
        """
        dead_plants = []
        expired_plants = []
        
        for pos, plant in list(self.plants.items()):
            x, y = pos
            terrain = self.terrain[x, y] # Needed for Obsidian check
            moisture = self.moisture[x, y]
            organic = self.organic_matter[x, y]
            
            # Check survival (organic matter reduces requirement)
            if not plant.can_survive(terrain, moisture, organic):
                dead_plants.append(pos)
                self.events.append(f"{plant.name} at ({x},{y}) died from drought")
                continue
            
            # Check longevity expiration (succession mechanic)
            if plant.should_expire():
                expired_plants.append((pos, plant))
                continue
            
            # Tick the plant - behavior methods handle the logic
            if plant.tick():
                # Plant is mature - call its on_mature behavior
                events = plant.on_mature(self, x, y)
                self.events.extend(events)
            
            # Try to spread using shared helper
            if random.random() < plant.spread_rate:
                self._try_spread(plant, x, y)
        
        # Process expired plants with their on_expire behavior
        for pos, plant in expired_plants:
            x, y = pos
            events = plant.on_expire(self, x, y)
            self.events.extend(events)
        
        # Remove dead and expired plants
        for pos in dead_plants:
            del self.plants[pos]
        for pos, _ in expired_plants:
            del self.plants[pos]
    
    def _try_spread(self, parent: Species, x: int, y: int):
        """Attempt to spread a plant to a neighboring tile."""
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        random.shuffle(directions)
        
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.GRID_SIZE and 0 <= ny < self.GRID_SIZE:
                # Check if we can place here
                if (nx, ny) not in self.plants:
                    new_plant = get_species(parent.species_id)
                    if new_plant.can_grow(self.terrain[nx, ny], self.moisture[nx, ny]):
                        self.plants[(nx, ny)] = new_plant
                        self.events.append(
                            f"{parent.name} spread to ({nx},{ny})"
                        )
                        break
    
    def step(self) -> tuple[list[str], dict | None]:
        """
        Run one simulation tick.
        Returns (events, stage_result) where stage_result is dict if stage completed.
        """
        self.events = []
        self.tick_count += 1
        
        # 1. Diffuse moisture
        self._diffuse_moisture()
        
        # 2. Process plant lifecycle
        self._process_plants()
        
        # 3. Capture analytics at intervals
        if self.tick_count % self.ANALYTICS_INTERVAL == 0:
            self._capture_analytics()
        
        # 4. Check stage victory condition
        stage_result = None
        is_victory, victory_msg = self.trials.check_victory(self.terrain, self.moisture)
        
        if is_victory and not self.trials.victory_shown:
            self.trials.victory_shown = True
            advanced, next_hint = self.trials.advance_stage()
            stage_result = {
                "victory": True,
                "message": victory_msg,
                "next_hint": next_hint,
                "advanced": advanced,
                "new_stage": self.trials.current_stage if advanced else None,
            }
            self.events.append(f"STAGE COMPLETE: {victory_msg}")
        
        # 5. Check failure condition (only if not victorious)
        elif not is_victory and not self.trials.victory_shown:
            is_failure, fail_hint = self.trials.check_failure(self.tick_count)
            if is_failure:
                stage_result = {
                    "victory": False,
                    "failure": True,
                    "message": "Trial Failed",
                    "hint": fail_hint,
                }
                self.events.append(f"TRIAL FAILED: {fail_hint}")
        
        return self.events, stage_result
    
    def _capture_analytics(self):
        """Capture world state snapshot for balance analysis."""
        terrain_counts = {
            "rock": int((self.terrain == TerrainType.ROCK).sum()),
            "soil": int((self.terrain == TerrainType.SOIL).sum()),
            "loam": int((self.terrain == TerrainType.LOAM).sum()),
            "obsidian": int((self.terrain == TerrainType.OBSIDIAN).sum()),
        }
        
        moisture_reach = self._calculate_reach()
        
        plant_counts = {}
        for plant in self.plants.values():
            plant_counts[plant.species_id] = plant_counts.get(plant.species_id, 0) + 1
        
        self.analytics_log.append({
            "tick": self.tick_count,
            "terrain": terrain_counts,
            "moisture_reach": moisture_reach,
            "plants": plant_counts,
            "total_plants": len(self.plants),
        })
    
    def get_analytics(self) -> list[dict]:
        """Get analytics log for balance analysis."""
        return self.analytics_log
    
    def place_seed(self, x: int, y: int, species_id: str) -> tuple[bool, str]:
        """
        Place a seed at the specified location.
        Returns (success, message).
        """
        # Validate coordinates
        if not (0 <= x < self.GRID_SIZE and 0 <= y < self.GRID_SIZE):
            return False, f"Invalid coordinates ({x}, {y})"
        
        # Get species first (need it for displacement check)
        try:
            plant = get_species(species_id)
        except ValueError as e:
            return False, str(e)
        
        # Check if already occupied - but allow displacement by higher-tier plants
        existing_plant = self.plants.get((x, y))
        organic = self.organic_matter[x, y]
        
        if existing_plant:
            if plant.can_displace(existing_plant):
                # Higher tier plant displaces lower tier
                terrain = self.terrain[x, y]
                moisture = self.moisture[x, y]
                if plant.can_grow(terrain, moisture, organic):
                    self.plants[(x, y)] = plant
                    return True, f"{plant.name} displaces {existing_plant.name} at ({x}, {y})"
                else:
                    terrain_name = TerrainType(terrain).name
                    effective_req = max(0.05, plant.growth_requirement - organic)
                    return False, (
                        f"{plant.name} cannot grow on {terrain_name} "
                        f"(needs moisture {effective_req:.2f}, current: {moisture:.2f})"
                    )
            else:
                return False, f"Location ({x}, {y}) occupied by {existing_plant.name}"
        
        # Check if plant can grow here
        terrain = self.terrain[x, y]
        moisture = self.moisture[x, y]
        
        # Special case: Lichen can also grow on Obsidian (to solve Trial 1)
        if species_id == "lichen" and terrain == TerrainType.OBSIDIAN:
            self.plants[(x, y)] = plant
            return True, f"Planted {plant.name} on Obsidian at ({x}, {y})"
        
        # Generate helpful error messages based on failure reason
        if not plant.can_grow(terrain, moisture, organic):
            terrain_name = TerrainType(terrain).name
            target_name = TerrainType(plant.target_terrain).name
            
            if terrain != plant.target_terrain:
                if species_id == "fern" and terrain == TerrainType.ROCK:
                    return False, "Roots cannot penetrate bare rock. Use Lichen first."
                return False, f"{plant.name} needs {target_name}, not {terrain_name}."
            
            if moisture < plant.growth_requirement:
                return False, (
                    f"Soil is too dry. Moisture must reach {plant.growth_requirement:.1f} "
                    f"(current: {moisture:.2f})"
                )
            
            return False, f"{plant.name} cannot grow here."
        
        self.plants[(x, y)] = plant
        return True, f"Planted {plant.name} at ({x}, {y})"
    
    def get_state(self) -> dict:
        """Get current simulation state as a dictionary."""
        plant_data = []
        for (x, y), plant in self.plants.items():
            plant_data.append({
                "species_id": plant.species_id,
                "name": plant.name,
                "age": plant.age,
                "x": x,
                "y": y,
            })
            
        return {
            "tick": self.tick_count,
            "terrain": self.terrain.tolist(),
            "moisture": self.moisture.tolist(),
            "max_reach": self._calculate_reach(),
            "plants": plant_data,
        }
    
    def _calculate_reach(self) -> int:
        """Calculate the furthest x-coordinate reached by moisture > 0.1."""
        reach = 0
        grid_size = self.GRID_SIZE
        # Scan each column to check if any tile has moisture > 0.1
        # Optimization: start from end? No, just iterate columns.
        for x in range(grid_size):
            # Check if any cell in column x has moisture > 0.1
            if (self.moisture[x, :] > 0.1).any():
                reach = x
        return reach

    def get_tile_status(self, x: int, y: int, species_id: str) -> dict:
        """
        Get detailed status for a tile regarding a specific species.
        Used for UI tooltips and ghosting (highlighting valid placements).
        """
        if not (0 <= x < self.GRID_SIZE and 0 <= y < self.GRID_SIZE):
            return {"valid": False, "reason": "Out of bounds"}
        
        terrain = self.terrain[x, y]
        moisture = self.moisture[x, y]
        terrain_name = TerrainType(terrain).name
        existing_plant = self.plants.get((x, y))
        
        try:
            species = get_species(species_id)
        except ValueError:
            return {"valid": False, "reason": "Unknown species"}
        
        organic = self.organic_matter[x, y]
        result = {
            "x": x,
            "y": y,
            "terrain": terrain_name,
            "moisture": round(moisture, 3),
            "organic_matter": bool(organic > 0),
            "moisture_requirement": species.growth_requirement,
            "target_terrain": TerrainType(species.target_terrain).name,
            "has_plant": existing_plant.species_id if existing_plant else None,
        }
        
        # Check if planting is valid
        if existing_plant:
            if species.can_displace(existing_plant):
                if species.can_grow(terrain, moisture, organic):
                    result["valid"] = True
                    result["hint"] = "optimal"
                    result["reason"] = f"Can displace {existing_plant.name}"
                else:
                    result["valid"] = False
                    result["hint"] = "blocked"
                    effective_req = max(0.05, species.growth_requirement - organic)
                    if moisture < effective_req:
                        result["reason"] = f"Too dry ({moisture:.2f} < {effective_req:.2f})"
                    else:
                        result["reason"] = f"Wrong terrain (need {result['target_terrain']})"
            else:
                result["valid"] = False
                result["hint"] = "blocked"
                result["reason"] = f"Occupied by {existing_plant.name}"
        elif species_id == "lichen" and terrain == TerrainType.OBSIDIAN:
            result["valid"] = True
            result["hint"] = "optimal"
            result["reason"] = "Crack the wall! Lichen can breach Obsidian."
        elif species.can_grow(terrain, moisture, organic):
            result["valid"] = True
            # Determine hint level based on moisture margin
            EPSILON = 1e-6
            effective_req = max(0.05, species.growth_requirement - organic) - EPSILON
            margin = moisture - effective_req
            if margin >= 0.2:
                result["hint"] = "optimal"
                if organic > 0:
                    result["reason"] = "Organic Matter buff active! Rapid growth."
                else:
                    result["reason"] = "High moisture! Rapid growth predicted."
            elif margin >= 0.05:
                result["hint"] = "risky"
                result["reason"] = f"Moisture is {moisture:.2f}. Growth possible but spread risk."
            else:
                result["hint"] = "risky"
                result["reason"] = f"Barely enough moisture ({moisture:.2f}). May struggle."
        else:
            result["valid"] = False
            result["hint"] = "blocked"
            if terrain == TerrainType.OBSIDIAN:
                if species_id == "fern":
                    result["reason"] = "Obsidian is too hard for Ferns. Try Lichen to crack the surface."
                else:
                    result["reason"] = "Even Lichen needs moisture to grow on Obsidian."
            elif terrain != species.target_terrain:
                if species_id == "fern" and terrain == TerrainType.ROCK:
                    result["reason"] = "Roots cannot penetrate bare rock. Use Lichen first."
                else:
                    result["reason"] = f"Need {result['target_terrain']}, not {terrain_name}."
            elif moisture < species.growth_requirement:
                if moisture > 0:
                    result["reason"] = f"Almost there! Moisture {moisture:.2f} → needs {species.growth_requirement}."
                else:
                    result["reason"] = f"No moisture. Extend Loam pathway to bring water here."
            else:
                result["reason"] = "Cannot grow here."
        
        return result
