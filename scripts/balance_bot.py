"""
Balance Bot - Automated testing for GreenGap balance tuning.

Runs headless simulations to analyze:
- Moisture reach over time
- Time to breach wall
- Plant survival rates

Usage:
    python scripts/balance_bot.py
    python scripts/balance_bot.py --trial breach
    python scripts/balance_bot.py --sweep moisture_decay_default 0.6 0.9 0.05
"""

import argparse
import sys
from pathlib import Path
from dataclasses import dataclass

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.engine import Simulation
from backend.config import Config, reload_config
from backend.plants import TerrainType


@dataclass
class TrialResult:
    """Result of a balance trial."""
    name: str
    success: bool
    ticks: int
    max_ticks: int
    moisture_reach: int
    terrain_converted: int
    final_plants: int
    message: str


def run_trial_breach(sim: Simulation, max_ticks: int = 200, target_x: int = 15) -> TrialResult:
    """
    Trial 1: The Breach
    Test if moisture can reach beyond the obsidian wall.
    """
    # Strategy: Place lichen on the wall to breach it
    wall_x = sim.OBSIDIAN_X

    # Spread moisture to the wall first
    for _ in range(50):
        sim.step()

    # Place lichen on the wall
    placements = [(wall_x, 0), (wall_x, 1), (wall_x, 2)]
    for x, y in placements:
        sim.place_seed(x, y, "lichen")

    # Run simulation
    for tick in range(max_ticks):
        sim.step()

        # Check win condition: moisture beyond wall
        if sim.moisture[target_x, :].max() > 0.1:
            return TrialResult(
                name="The Breach",
                success=True,
                ticks=sim.tick_count,
                max_ticks=max_ticks,
                moisture_reach=target_x,
                terrain_converted=int((sim.terrain == TerrainType.SOIL).sum()),
                final_plants=len(sim.plants),
                message=f"SUCCESS: Moisture reached x={target_x} in {sim.tick_count} ticks",
            )

    # Failed
    moisture_reach = 0
    for x in range(sim.GRID_SIZE):
        if sim.moisture[x, :].max() > 0.1:
            moisture_reach = x

    return TrialResult(
        name="The Breach",
        success=False,
        ticks=sim.tick_count,
        max_ticks=max_ticks,
        moisture_reach=moisture_reach,
        terrain_converted=int((sim.terrain == TerrainType.SOIL).sum()),
        final_plants=len(sim.plants),
        message=f"FAIL: Moisture stalled at x={moisture_reach}",
    )


def run_trial_long_march(sim: Simulation, max_ticks: int = 500) -> TrialResult:
    """
    Trial 2: The Long March
    Test if moisture can reach (19, 19) using fern chains.
    """
    target = (19, 19)

    # Strategy: Create a green belt of soil/loam
    # Start with lichen near well
    for _ in range(10):
        sim.step()

    # Place a chain of seeds
    for x in range(2, 8, 2):
        sim.place_seed(x, 0, "lichen")

    # Run simulation
    for tick in range(max_ticks):
        sim.step()

        # Check win condition
        if sim.moisture[target[0], target[1]] > 0.1:
            return TrialResult(
                name="The Long March",
                success=True,
                ticks=sim.tick_count,
                max_ticks=max_ticks,
                moisture_reach=target[0],
                terrain_converted=int((sim.terrain != TerrainType.ROCK).sum()),
                final_plants=len(sim.plants),
                message=f"SUCCESS: Moisture reached {target} in {sim.tick_count} ticks",
            )

    # Failed
    moisture_reach = 0
    for x in range(sim.GRID_SIZE):
        if sim.moisture[x, :].max() > 0.1:
            moisture_reach = x

    return TrialResult(
        name="The Long March",
        success=False,
        ticks=sim.tick_count,
        max_ticks=max_ticks,
        moisture_reach=moisture_reach,
        terrain_converted=int((sim.terrain != TerrainType.ROCK).sum()),
        final_plants=len(sim.plants),
        message=f"FAIL: Moisture stalled at x={moisture_reach}",
    )


def run_baseline(sim: Simulation, max_ticks: int = 100) -> TrialResult:
    """
    Phase A: Fluidity baseline
    Test that moisture CANNOT reach wall without plants.
    """
    for _ in range(max_ticks):
        sim.step()

    # Find moisture reach
    moisture_reach = 0
    for x in range(sim.GRID_SIZE):
        if sim.moisture[x, :].max() > 0.1:
            moisture_reach = x

    # Should NOT reach wall
    success = moisture_reach < sim.OBSIDIAN_X

    return TrialResult(
        name="Baseline Fluidity",
        success=success,
        ticks=sim.tick_count,
        max_ticks=max_ticks,
        moisture_reach=moisture_reach,
        terrain_converted=0,
        final_plants=0,
        message=f"{'PASS' if success else 'FAIL'}: Natural moisture reaches x={moisture_reach} (wall at x={sim.OBSIDIAN_X})",
    )


def print_result(result: TrialResult):
    """Pretty print a trial result."""
    status = "✅" if result.success else "❌"
    print(f"\n{'='*60}")
    print(f"{status} {result.name}")
    print(f"{'='*60}")
    print(f"  Result: {result.message}")
    print(f"  Ticks: {result.ticks}/{result.max_ticks}")
    print(f"  Moisture Reach: x={result.moisture_reach}")
    print(f"  Terrain Converted: {result.terrain_converted} tiles")
    print(f"  Plants Alive: {result.final_plants}")


def run_sweep(param_path: str, start: float, end: float, step: float):
    """
    Run parameter sweep to find optimal values.

    Args:
        param_path: Dot-separated path like "simulation.moisture_decay_default"
        start: Starting value
        end: Ending value
        step: Step size
    """
    print(f"\n{'='*60}")
    print(f"Parameter Sweep: {param_path}")
    print(f"Range: {start} to {end} (step {step})")
    print(f"{'='*60}")

    results = []
    value = start

    while value <= end:
        # Create config with modified value
        config = Config.load()

        # Parse path and set value
        parts = param_path.split(".")
        if parts[0] == "simulation":
            setattr(config.simulation, parts[1], value)

        # Run trial
        sim = Simulation(config)
        result = run_trial_breach(sim, max_ticks=200)

        results.append((value, result))
        status = "✅" if result.success else "❌"
        print(f"  {param_path}={value:.2f}: {status} (reach={result.moisture_reach}, ticks={result.ticks})")

        value += step

    # Summary
    print(f"\n{'='*60}")
    print("Sweep Summary")
    print(f"{'='*60}")

    successes = [r for v, r in results if r.success]
    if successes:
        fastest = min(r.ticks for r in successes)
        best_value = [v for v, r in results if r.success and r.ticks == fastest][0]
        print(f"  Best value: {best_value:.2f} (solved in {fastest} ticks)")
    else:
        print("  No configuration succeeded")


def main():
    parser = argparse.ArgumentParser(description="GreenGap Balance Bot")
    parser.add_argument("--trial", choices=["breach", "march", "baseline", "all"],
                        default="all", help="Which trial to run")
    parser.add_argument("--sweep", nargs=4, metavar=("PARAM", "START", "END", "STEP"),
                        help="Run parameter sweep")
    parser.add_argument("--ticks", type=int, default=200, help="Max ticks for trials")

    args = parser.parse_args()

    print("\n" + "="*60)
    print("GreenGap Balance Bot")
    print("="*60)

    if args.sweep:
        param, start, end, step = args.sweep
        run_sweep(param, float(start), float(end), float(step))
        return

    trials = {
        "baseline": run_baseline,
        "breach": run_trial_breach,
        "march": run_trial_long_march,
    }

    if args.trial == "all":
        for name, trial_fn in trials.items():
            sim = Simulation()
            result = trial_fn(sim, max_ticks=args.ticks)
            print_result(result)
    else:
        sim = Simulation()
        result = trials[args.trial](sim, max_ticks=args.ticks)
        print_result(result)

    print()


if __name__ == "__main__":
    main()
