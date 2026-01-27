"""
Trial Manager for GreenGap - Mechanical Gating System.

Handles stage progression, species unlocking, and victory conditions.
Each stage teaches a specific mechanic before unlocking the next.
"""

from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum


class GoalType(Enum):
    MOISTURE_REACH = "moisture_reach"
    TERRAIN_AT = "terrain_at"
    TERRAIN_COUNT = "terrain_count"


@dataclass
class Stage:
    """Definition of a game stage/trial."""
    number: int
    name: str
    description: str
    goal_type: GoalType
    unlocked_species: list[str]
    max_ticks: int
    victory_message: str
    hint_on_reveal: str
    next_unlock: str = ""
    fail_hint: str = ""
    
    # Goal parameters (vary by goal_type)
    target_x: int = 0
    target_y: int = 0
    target_moisture: float = 0.1
    target_terrain: int = 0
    target_count: int = 0
    
    @classmethod
    def from_config(cls, number: int, config: dict) -> "Stage":
        """Create a Stage from config dictionary."""
        return cls(
            number=number,
            name=config.get("name", f"Stage {number}"),
            description=config.get("description", ""),
            goal_type=GoalType(config.get("goal_type", "moisture_reach")),
            unlocked_species=config.get("unlocked_species", ["lichen"]),
            max_ticks=config.get("max_ticks", 200),
            victory_message=config.get("victory_message", "Stage complete!"),
            hint_on_reveal=config.get("hint_on_reveal", ""),
            next_unlock=config.get("next_unlock", ""),
            fail_hint=config.get("fail_hint", ""),
            target_x=config.get("target_x", 0),
            target_y=config.get("target_y", 0),
            target_moisture=config.get("target_moisture", 0.1),
            target_terrain=config.get("target_terrain", 0),
            target_count=config.get("target_count", 0),
        )


@dataclass
class StageManager:
    """
    Manages stage progression and mechanical gating.
    
    The game starts at Stage 1 with only Lichen available.
    Each stage has a goal condition that, when met, unlocks the next stage.
    """
    current_stage: int = 1
    stages: dict[int, Stage] = field(default_factory=dict)
    stage_completed: dict[int, bool] = field(default_factory=dict)
    victory_shown: bool = False
    
    @classmethod
    def from_config(cls, config: dict) -> "StageManager":
        """Create StageManager from config dictionary."""
        stages_config = config.get("stages", {})
        stages = {}
        
        for key, stage_config in stages_config.items():
            number = int(key)
            stages[number] = Stage.from_config(number, stage_config)
        
        # Use debug.start_stage if specified
        start = config.get("debug", {}).get("start_stage", 1)
        
        return cls(
            current_stage=start,
            stages=stages,
            stage_completed={n: False for n in stages.keys()},
        )
    
    def reset(self):
        """Reset victory flag for current stage."""
        self.victory_shown = False
    
    def get_current_stage(self) -> Optional[Stage]:
        """Get the current stage definition."""
        return self.stages.get(self.current_stage)
    
    def get_unlocked_species(self) -> list[str]:
        """Get list of currently unlocked species."""
        stage = self.get_current_stage()
        if stage:
            return stage.unlocked_species
        return ["lichen"]  # Default fallback
    
    def is_species_unlocked(self, species_id: str) -> bool:
        """Check if a species is unlocked in the current stage."""
        return species_id in self.get_unlocked_species()
    
    def check_victory(
        self,
        terrain_grid: Any,  # numpy array
        moisture_grid: Any,  # numpy array
    ) -> tuple[bool, str]:
        """
        Check if current stage victory condition is met.
        Returns (is_victory, message).
        """
        stage = self.get_current_stage()
        if not stage:
            return False, ""
        
        import numpy as np
        
        if stage.goal_type == GoalType.MOISTURE_REACH:
            # Check if moisture >= target at target_x (any y)
            x = stage.target_x
            target_y = getattr(stage, 'target_y', None)
            
            if target_y is not None and target_y > 0:
                # Check specific tile
                if moisture_grid[x, target_y] >= stage.target_moisture:
                    return True, stage.victory_message
            else:
                # Check any tile at target_x
                for y in range(moisture_grid.shape[1]):
                    # Use EPSILON for float comparison (consistent with plants.py)
                    if moisture_grid[x, y] >= (stage.target_moisture - 1e-6):
                        return True, stage.victory_message
                        
        elif stage.goal_type == GoalType.TERRAIN_AT:
            # Check if terrain at target position matches target_terrain
            x, y = stage.target_x, stage.target_y
            if terrain_grid[x, y] == stage.target_terrain:
                return True, stage.victory_message
                
        elif stage.goal_type == GoalType.TERRAIN_COUNT:
            # Check if total count of specific terrain meets target
            count = np.count_nonzero(terrain_grid == stage.target_terrain)
            if count >= stage.target_count:
                return True, stage.victory_message
        
        return False, ""
    
    def check_failure(self, tick_count: int) -> tuple[bool, str]:
        """
        Check if current stage failure condition is met (timeout).
        Returns (is_failure, hint).
        """
        stage = self.get_current_stage()
        if not stage:
            return False, ""
            
        if tick_count > stage.max_ticks:
            return True, stage.fail_hint or "You ran out of time! Try optimising your placement."
            
        return False, ""
    
    def advance_stage(self) -> tuple[bool, str]:
        """
        Advance to the next stage.
        Returns (advanced, next_stage_hint).
        """
        self.stage_completed[self.current_stage] = True
        
        next_stage = self.current_stage + 1
        if next_stage in self.stages:
            old_stage = self.get_current_stage()
            self.current_stage = next_stage
            new_stage = self.get_current_stage()
            
            # Get unlock message from completed stage
            unlock_msg = old_stage.next_unlock if old_stage else ""
            hint_msg = new_stage.hint_on_reveal if new_stage else ""
            
            # Reset victory flag for the new stage
            self.victory_shown = False
            
            return True, f"{unlock_msg}\n\n{hint_msg}"
        
        return False, "All stages complete! You've mastered the Xylem Logic."
    
    def get_state(self) -> dict:
        """Get trial manager state for API response."""
        stage = self.get_current_stage()
        return {
            "current_stage": self.current_stage,
            "stage_name": stage.name if stage else "Complete",
            "stage_description": stage.description if stage else "",
            "unlocked_species": self.get_unlocked_species(),
            "victory_message": stage.victory_message if stage else "",
            "hint": stage.hint_on_reveal if stage else "",
            "max_ticks": stage.max_ticks if stage else 0,
            "completed_stages": [n for n, v in self.stage_completed.items() if v],
        }
