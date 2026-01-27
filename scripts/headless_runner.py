"""
Headless Simulation Runner for GreenGap.

Runs automated playtests at high speed to validate game balance.
Implements a "Greedy Agent" that plants optimally toward a goal.

Usage:
    python scripts/headless_runner.py
    python scripts/headless_runner.py --goal 19,19 --runs 100
    python scripts/headless_runner.py --sweep decay 0.6 0.9 0.05 --output results.csv
"""

import argparse
import csv
import sys
import random
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.engine import Simulation
from backend.config import Config, SimulationConfig
from backend.plants import TerrainType, get_species


@dataclass
class RunResult:
    """Result of a single simulation run."""
    success: bool
    ticks: int
    max_ticks: int
    moisture_reach: int
    soil_created: int
    loam_created: int
    final_plants: int
    decay_rate: float
    goal: tuple[int, int]


def calculate_theoretical_max_reach(decay: float, threshold: float = 0.1) -> int:
    """
    Calculate the theoretical maximum moisture reach.
    
    Moisture = 1.0 * decay^distance
    We solve for distance where moisture = threshold:
    threshold = decay^distance
    distance = log(threshold) / log(decay)
    """
    import math
    if decay >= 1.0 or decay <= 0.0:
        return 0
    return int(math.log(threshold) / math.log(decay))


def get_frontier_tiles(sim: Simulation, min_moisture: float = 0.1) -> list[tuple[int, int]]:
    """
    Find tiles at the edge of the moisture frontier.
    These are valid placement spots for expansion.
    """
    frontier = []
    for x in range(sim.GRID_SIZE):
        for y in range(sim.GRID_SIZE):
            if sim.moisture[x, y] >= min_moisture:
                # Check if this is Rock or Obsidian (plantable for lichen)
                if sim.terrain[x, y] in [TerrainType.ROCK, TerrainType.OBSIDIAN]:
                    if (x, y) not in sim.plants:
                        frontier.append((x, y))
    
    # Sort by distance from well (furthest first for greedy expansion)
    frontier.sort(key=lambda p: p[0] + p[1], reverse=True)
    return frontier


def get_fern_tiles(sim: Simulation) -> list[tuple[int, int]]:
    """Find tiles suitable for Fern planting."""
    fern_tiles = []
    for x in range(sim.GRID_SIZE):
        for y in range(sim.GRID_SIZE):
            # Fern needs Soil with moisture >= 0.4
            if sim.terrain[x, y] == TerrainType.SOIL:
                if sim.moisture[x, y] >= 0.4:
                    if (x, y) not in sim.plants:
                        fern_tiles.append((x, y))
    
    # Sort by distance from well (furthest first)
    fern_tiles.sort(key=lambda p: p[0] + p[1], reverse=True)
    return fern_tiles


def greedy_agent_step(sim: Simulation, goal: tuple[int, int]) -> bool:
    """
    Execute one decision step of the greedy agent.
    Returns True if a plant was placed.
    """
    # Strategy 1: Plant Ferns on Soil (upgrades to Loam for better retention)
    fern_tiles = get_fern_tiles(sim)
    if fern_tiles:
        # Prefer tiles closer to goal
        fern_tiles.sort(key=lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1]))
        for x, y in fern_tiles[:2]:  # Plant up to 2 ferns per step
            success, _ = sim.place_seed(x, y, "fern")
            if success:
                return True
    
    # Strategy 2: Plant Lichen on frontier Rock tiles
    frontier = get_frontier_tiles(sim)
    if frontier:
        # Prefer tiles closer to goal
        frontier.sort(key=lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1]))
        for x, y in frontier[:3]:  # Plant up to 3 lichen per step
            success, _ = sim.place_seed(x, y, "lichen")
            if success:
                return True
    
    return False


def check_victory(sim: Simulation, goal: tuple[int, int]) -> bool:
    """Check if moisture has reached the goal."""
    x, y = goal
    if 0 <= x < sim.GRID_SIZE and 0 <= y < sim.GRID_SIZE:
        return sim.moisture[x, y] >= 0.1
    return False


def run_simulation(
    goal: tuple[int, int] = (19, 19),
    max_ticks: int = 500,
    decay_override: Optional[float] = None,
    agent_interval: int = 10,
    seed: Optional[int] = None,
) -> RunResult:
    """
    Run a single simulation with the greedy agent.
    
    Args:
        goal: Target coordinates to reach with moisture
        max_ticks: Maximum ticks before failure
        decay_override: Override the default moisture decay
        agent_interval: Ticks between agent decisions
        seed: Random seed for reproducibility
    """
    if seed is not None:
        random.seed(seed)
    
    # Create config with optional decay override
    config = Config.load()
    if decay_override is not None:
        config.simulation.moisture_decay_default = decay_override
    
    sim = Simulation(config)
    
    for tick in range(max_ticks):
        sim.step()
        
        # Agent makes decisions periodically
        if tick % agent_interval == 0:
            greedy_agent_step(sim, goal)
        
        # Check victory
        if check_victory(sim, goal):
            return RunResult(
                success=True,
                ticks=tick,
                max_ticks=max_ticks,
                moisture_reach=goal[0],
                soil_created=int((sim.terrain == TerrainType.SOIL).sum()),
                loam_created=int((sim.terrain == TerrainType.LOAM).sum()),
                final_plants=len(sim.plants),
                decay_rate=config.simulation.moisture_decay_default,
                goal=goal,
            )
    
    # Failed - find actual reach
    moisture_reach = 0
    for x in range(sim.GRID_SIZE):
        if sim.moisture[x, :].max() >= 0.1:
            moisture_reach = x
    
    return RunResult(
        success=False,
        ticks=max_ticks,
        max_ticks=max_ticks,
        moisture_reach=moisture_reach,
        soil_created=int((sim.terrain == TerrainType.SOIL).sum()),
        loam_created=int((sim.terrain == TerrainType.LOAM).sum()),
        final_plants=len(sim.plants),
        decay_rate=config.simulation.moisture_decay_default,
        goal=goal,
    )


def run_sweep(
    param: str,
    start: float,
    end: float,
    step: float,
    goal: tuple[int, int],
    runs_per_value: int = 10,
    output_file: Optional[str] = None,
) -> list[dict]:
    """
    Run a parameter sweep to find balance breakpoints.
    """
    results = []
    value = start
    
    print(f"\n{'='*60}")
    print(f"Parameter Sweep: {param}")
    print(f"Range: {start:.2f} to {end:.2f} (step {step:.2f})")
    print(f"Runs per value: {runs_per_value}")
    print(f"Goal: {goal}")
    print(f"{'='*60}\n")
    
    while value <= end:
        successes = 0
        total_ticks = 0
        
        for run in range(runs_per_value):
            if param == "decay":
                result = run_simulation(
                    goal=goal,
                    decay_override=value,
                    seed=run * 1000 + int(value * 100),
                )
            else:
                result = run_simulation(goal=goal)
            
            if result.success:
                successes += 1
                total_ticks += result.ticks
            
            results.append({
                "decay_rate": value,
                "run": run,
                "success": result.success,
                "ticks": result.ticks,
                "moisture_reach": result.moisture_reach,
                "soil_created": result.soil_created,
                "loam_created": result.loam_created,
            })
        
        success_rate = successes / runs_per_value * 100
        avg_ticks = total_ticks / max(successes, 1)
        
        status = "✅" if success_rate >= 80 else "⚠️" if success_rate >= 50 else "❌"
        print(f"{status} decay={value:.2f}: {success_rate:.0f}% success, avg {avg_ticks:.0f} ticks")
        
        value += step
    
    # Save to CSV if requested
    if output_file:
        with open(output_file, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        print(f"\nResults saved to {output_file}")
    
    return results


def print_result(result: RunResult):
    """Pretty print a simulation result."""
    status = "✅ SUCCESS" if result.success else "❌ FAILED"
    print(f"\n{'='*50}")
    print(f"{status}")
    print(f"{'='*50}")
    print(f"  Goal: {result.goal}")
    print(f"  Ticks: {result.ticks}/{result.max_ticks}")
    print(f"  Moisture Reach: x={result.moisture_reach}")
    print(f"  Terrain: {result.soil_created} Soil, {result.loam_created} Loam")
    print(f"  Plants Alive: {result.final_plants}")
    print(f"  Decay Rate: {result.decay_rate}")
    
    # Theoretical max reach
    max_reach = calculate_theoretical_max_reach(result.decay_rate)
    print(f"  Theoretical Max: x={max_reach} (with perfect Loam)")


def main():
    parser = argparse.ArgumentParser(description="GreenGap Headless Runner")
    parser.add_argument("--goal", type=str, default="15,0",
                        help="Goal coordinates as x,y")
    parser.add_argument("--runs", type=int, default=1,
                        help="Number of simulation runs")
    parser.add_argument("--max-ticks", type=int, default=500,
                        help="Maximum ticks per run")
    parser.add_argument("--sweep", nargs=4, metavar=("PARAM", "START", "END", "STEP"),
                        help="Run parameter sweep")
    parser.add_argument("--output", type=str,
                        help="Output CSV file for sweep results")
    
    args = parser.parse_args()
    
    # Parse goal
    goal_parts = args.goal.split(",")
    goal = (int(goal_parts[0]), int(goal_parts[1]))
    
    print("\n" + "="*60)
    print("GreenGap Headless Runner")
    print("="*60)
    
    # Theoretical analysis
    config = Config.load()
    max_reach = calculate_theoretical_max_reach(config.simulation.moisture_decay_default)
    print(f"\nTheoretical Analysis:")
    print(f"  Default decay: {config.simulation.moisture_decay_default}")
    print(f"  Max reach (Rock): x={max_reach}")
    max_reach_loam = calculate_theoretical_max_reach(config.simulation.moisture_decay_loam)
    print(f"  Max reach (Loam): x={max_reach_loam}")
    
    if args.sweep:
        param, start, end, step = args.sweep
        run_sweep(
            param=param,
            start=float(start),
            end=float(end),
            step=float(step),
            goal=goal,
            output_file=args.output,
        )
    else:
        for run in range(args.runs):
            result = run_simulation(
                goal=goal,
                max_ticks=args.max_ticks,
                seed=run,
            )
            print_result(result)
    
    print()


if __name__ == "__main__":
    main()
