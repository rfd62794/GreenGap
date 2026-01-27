"""
Solvability tests for GreenGap balance validation.

These tests ensure levels are mathematically possible and
the game's balance constants are within playable ranges.
"""

import pytest
import math

from backend.engine import Simulation
from backend.config import Config, get_config
from backend.plants import TerrainType


def calculate_max_reach(decay: float, threshold: float = 0.1) -> int:
    """
    Calculate theoretical maximum moisture reach.
    
    Moisture decays as: moisture = 1.0 * decay^distance
    Solving for distance when moisture = threshold:
    distance = log(threshold) / log(decay)
    """
    if decay >= 1.0 or decay <= 0.0:
        return 0
    return int(math.log(threshold) / math.log(decay))


class TestSolvability:
    """Tests to ensure game levels are mathematically possible."""
    
    def test_moisture_cannot_reach_wall_naturally(self):
        """Without Loam, moisture should NOT reach the wall at x=10."""
        config = get_config()
        max_reach = calculate_max_reach(config.simulation.moisture_decay_default)
        
        assert max_reach < 10, (
            f"Decay {config.simulation.moisture_decay_default} allows reach x={max_reach}, "
            f"which defeats the purpose of the wall puzzle."
        )
    
    def test_moisture_can_reach_wall_with_loam(self):
        """With Loam terrain, moisture SHOULD be able to reach well past the wall."""
        config = get_config()
        max_reach = calculate_max_reach(config.simulation.moisture_decay_loam)
        
        assert max_reach >= 19, (
            f"Loam decay {config.simulation.moisture_decay_loam} only allows reach x={max_reach}. "
            f"Goal at (19,19) is impossible!"
        )
    
    def test_lichen_can_survive_near_well(self):
        """Lichen should be able to survive near the well."""
        sim = Simulation()
        
        # Run 5 ticks to establish moisture
        for _ in range(5):
            sim.step()
        
        # Check moisture at x=2 (adjacent to well)
        lichen_species = __import__('backend.plants', fromlist=['get_species']).get_species('lichen')
        moisture_at_2 = sim.moisture[2, 0]
        
        assert moisture_at_2 >= lichen_species.growth_requirement, (
            f"Moisture at x=2 is {moisture_at_2:.3f}, "
            f"but Lichen needs {lichen_species.growth_requirement}. "
            f"No valid starting positions!"
        )
    
    def test_fern_moisture_is_achievable(self):
        """Fern's 0.4 moisture requirement should be achievable on Loam near well."""
        sim = Simulation()
        
        # Create Loam near well
        sim.terrain[2, 0] = TerrainType.LOAM
        
        # Run 10 ticks
        for _ in range(10):
            sim.step()
        
        fern_species = __import__('backend.plants', fromlist=['get_species']).get_species('fern')
        moisture_at_2 = sim.moisture[2, 0]
        
        assert moisture_at_2 >= fern_species.growth_requirement, (
            f"Moisture at x=2 with Loam is {moisture_at_2:.3f}, "
            f"but Fern needs {fern_species.growth_requirement}. "
            f"Fern is unusable!"
        )
    
    def test_breach_is_possible(self):
        """
        The 'Breach' trial should be mathematically possible.
        Moisture should reach just past the wall (x=11) within 200 ticks
        if Loam is created optimally.
        """
        sim = Simulation()
        
        # Create a line of Loam from well to wall
        for x in range(2, 10):
            sim.terrain[x, 0] = TerrainType.LOAM
        
        # Breach the wall
        sim.terrain[10, 0] = TerrainType.SOIL
        
        # Run simulation
        for _ in range(50):
            sim.step()
        
        # Moisture should flow through
        assert sim.moisture[11, 0] > 0.0, (
            "Even with Loam path and breached wall, moisture didn't reach x=11. "
            "Game is impossible!"
        )
    
    def test_succession_timing_is_reasonable(self):
        """
        Lichen should transform terrain before expiring.
        action_ticks < (action_ticks + longevity) should allow conversion.
        """
        from backend.plants import create_lichen
        
        lichen = create_lichen()
        
        # Lichen should convert terrain BEFORE expiring
        assert lichen.action_ticks < (lichen.action_ticks + lichen.longevity), (
            f"Lichen action_ticks ({lichen.action_ticks}) >= total lifespan "
            f"({lichen.action_ticks + lichen.longevity}). It expires before doing anything!"
        )
        
        # Reasonable timing: conversion should happen in < 10 ticks
        assert lichen.action_ticks <= 10, (
            f"Lichen takes {lichen.action_ticks} ticks to convert. Too slow for fun gameplay!"
        )


class TestBalanceConstants:
    """Tests for game balance constants."""
    
    def test_decay_ordering(self):
        """Loam should have better retention than standard terrain."""
        config = get_config()
        
        assert config.simulation.moisture_decay_loam > config.simulation.moisture_decay_default, (
            "Loam should have HIGHER decay (closer to 1.0) for better retention!"
        )
    
    def test_tier_ordering(self):
        """Fern should have higher tier than Lichen for displacement."""
        from backend.plants import create_lichen, create_fern
        
        lichen = create_lichen()
        fern = create_fern()
        
        assert fern.tier > lichen.tier, (
            f"Fern tier ({fern.tier}) should be > Lichen tier ({lichen.tier}) "
            f"for succession to work!"
        )
    
    def test_longevity_allows_succession(self):
        """Pioneer plants should expire to make room for stabilizers."""
        from backend.plants import create_lichen, create_fern
        
        lichen = create_lichen()
        fern = create_fern()
        
        assert lichen.longevity > 0, "Lichen should have finite longevity for succession!"
        assert fern.longevity == 0, "Fern should be immortal (top of succession chain)!"

    def test_breach_gating(self):
        """
        REGRESSION TEST: Ensure the Obsidian wall (x>=10) is UNREACHABLE
        without using Loam. This forces the player to engage with the Fern mechanic.
        """
        config = get_config()
        
        # 1. Verify default decay PREVENTS reach to x=10
        # Formula: moisture = 1.0 * decay^distance
        # At x=10 (distance 9 from well edge x=1), moisture must be < 0.1
        distance_to_wall = 9
        moisture_at_wall = 1.0 * (config.simulation.moisture_decay_default ** distance_to_wall)
        
        assert moisture_at_wall < 0.1, (
            f"Balance Breaker! Default decay ({config.simulation.moisture_decay_default}) "
            f"allows moisture {moisture_at_wall:.3f} at wall (need < 0.1). "
            f"Lichen can reach wall without Loam!"
        )
        
        # 2. Verify Loam decay ALLOWS reach to x=10
        moisture_with_loam = 1.0 * (config.simulation.moisture_decay_loam ** distance_to_wall)
        
        assert moisture_with_loam >= 0.1, (
            f"Impossible Level! Loam decay ({config.simulation.moisture_decay_loam}) "
            f"only allows moisture {moisture_with_loam:.3f} at wall (need >= 0.1). "
            f"Player cannot breach wall even with perfect play!"
        )
