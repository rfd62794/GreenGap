"""
Configuration loader for GreenGap.

Loads balance parameters from config.yaml and provides typed access.
"""

import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SpeciesConfig:
    """Configuration for a plant species."""
    name: str
    target_terrain: int
    result_terrain: int
    moisture_requirement: float
    action_ticks: int
    spread_rate: float
    can_grow_on_obsidian: bool = False


@dataclass
class SimulationConfig:
    """Configuration for simulation parameters."""
    grid_size: int = 20
    well_position: tuple[int, int] = (0, 0)
    well_size: int = 2
    obsidian_wall_x: int = 10
    moisture_decay_rock: float = 0.50
    moisture_decay_soil: float = 0.75
    moisture_decay_loam: float = 0.95
    analytics_interval: int = 50


@dataclass
class TrialConfig:
    """Configuration for a balance trial."""
    name: str
    description: str
    max_ticks: int
    target_x: Optional[int] = None
    target_position: Optional[tuple[int, int]] = None


@dataclass
class DebugConfig:
    """Debug settings."""
    show_moisture_values: bool = False
    log_events: bool = True
    seed_randomness: bool = True


@dataclass
class Config:
    """Complete configuration container."""
    simulation: SimulationConfig
    species: dict[str, SpeciesConfig]
    trials: dict[str, TrialConfig]
    debug: DebugConfig
    raw_config: dict = field(default_factory=dict)  # For StageManager

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Config":
        """Load configuration from YAML file."""
        if path is None:
            # Default to project root config.yaml
            path = Path(__file__).parent.parent / "config.yaml"

        if not path.exists():
            # Return defaults if no config file
            return cls.defaults()

        with open(path, "r") as f:
            data = yaml.safe_load(f)

        return cls.from_dict(data)

    @classmethod
    def defaults(cls) -> "Config":
        """Return default configuration."""
        return cls(
            simulation=SimulationConfig(),
            species={
                "lichen": SpeciesConfig(
                    name="Arctic Lichen",
                    target_terrain=0,
                    result_terrain=1,
                    moisture_requirement=0.1,
                    action_ticks=3,
                    spread_rate=0.10,
                    can_grow_on_obsidian=True,
                ),
                "fern": SpeciesConfig(
                    name="Forest Fern",
                    target_terrain=1,
                    result_terrain=2,
                    moisture_requirement=0.4,
                    action_ticks=5,
                    spread_rate=0.15,
                ),
            },
            trials={
                "breach": TrialConfig(
                    name="The Breach",
                    description="Get life to the East of the Obsidian Wall",
                    target_x=15,
                    max_ticks=200,
                ),
            },
            debug=DebugConfig(),
            raw_config={"stages": {}, "debug": {}},  # Empty stages for defaults
        )

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        """Parse configuration from dictionary."""
        sim_data = data.get("simulation", {})
        well_pos = sim_data.get("well_position", [0, 0])

        simulation = SimulationConfig(
            grid_size=sim_data.get("grid_size", 20),
            well_position=(well_pos[0], well_pos[1]),
            well_size=sim_data.get("well_size", 2),
            obsidian_wall_x=sim_data.get("obsidian_wall_x", 10),
            moisture_decay_rock=sim_data.get("moisture_decay_rock", 0.50),
            moisture_decay_soil=sim_data.get("moisture_decay_soil", 0.75),
            moisture_decay_loam=sim_data.get("moisture_decay_loam", 0.95),
            analytics_interval=sim_data.get("analytics_interval", 50),
        )

        species = {}
        for species_id, spec_data in data.get("species", {}).items():
            species[species_id] = SpeciesConfig(
                name=spec_data.get("name", species_id),
                target_terrain=spec_data.get("target_terrain", 0),
                result_terrain=spec_data.get("result_terrain", 1),
                moisture_requirement=spec_data.get("moisture_requirement", 0.1),
                action_ticks=spec_data.get("action_ticks", 3),
                spread_rate=spec_data.get("spread_rate", 0.1),
                can_grow_on_obsidian=spec_data.get("can_grow_on_obsidian", False),
            )

        trials = {}
        for trial_id, trial_data in data.get("trials", {}).items():
            target_pos = trial_data.get("target_position")
            trials[trial_id] = TrialConfig(
                name=trial_data.get("name", trial_id),
                description=trial_data.get("description", ""),
                max_ticks=trial_data.get("max_ticks", 200),
                target_x=trial_data.get("target_x"),
                target_position=tuple(target_pos) if target_pos else None,
            )

        debug_data = data.get("debug", {})
        debug = DebugConfig(
            show_moisture_values=debug_data.get("show_moisture_values", False),
            log_events=debug_data.get("log_events", True),
            seed_randomness=debug_data.get("seed_randomness", True),
        )

        return cls(
            simulation=simulation,
            species=species,
            trials=trials,
            debug=debug,
            raw_config=data,  # Store raw for TrialManager
        )


# Global config instance (lazy loaded)
_config: Optional[Config] = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def reload_config(path: Optional[Path] = None) -> Config:
    """Reload configuration from file."""
    global _config
    _config = Config.load(path)
    return _config
