
import sys
import os
import time

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.engine import Simulation
from backend.config import get_config

def run_feasibility_test():
    print("🌱 Starting Feasibility Solver...")
    
    config = get_config()
    sim = Simulation(config)
    
    # ---------------------------------------------------------
    # TEST 1: STAGE 1 (Succession)
    # ---------------------------------------------------------
    print("\n[TEST 1] Testing Stage 1: Succession (5 Soil Tiles)")
    # Manually set stage and reset terrain/plants
    sim.trials.current_stage = 1
    sim.reset()
    
    max_ticks = 200
    victory = False
    
    for tick in range(max_ticks):
        # AI Logic: Plant Lichen everywhere possible
        actions_taken = 0
        grid_size = sim.GRID_SIZE
        
        for x in range(grid_size):
            for y in range(grid_size):
                # Try planting Lichen
                status = sim.get_tile_status(x, y, "lichen")
                if status["valid"] and not status["has_plant"]:
                    sim.place_seed(x, y, "lichen")
                    actions_taken += 1
        
        events, result = sim.step()
        
        if result and result.get("victory"):
            print(f"✅ Stage 1 Clear in {tick} ticks!")
            victory = True
            break
            
    if not victory:
        print("❌ Stage 1 Failed to clear.")
        return

    # ---------------------------------------------------------
    # TEST 2: STAGE 2 (The Breach)
    # ---------------------------------------------------------
    print("\n[TEST 2] Testing Stage 2: The Breach (Crack Obsidian)")
    sim.trials.current_stage = 2
    sim.reset()
    
    victory = False
    
    for tick in range(max_ticks):
        actions_taken = 0
        grid_size = sim.GRID_SIZE
        
        # DEBUG: Check Wall Status
        wall_terrain = sim.get_terrain(10, 0) # Sample one tile
        if tick % 10 == 0:
            print(f"Tick {tick}: Reach {sim._calculate_reach()} | Wall(10,0) is {wall_terrain} | Moisture(9,0)={sim.get_moisture(9,0):.2f}")
        
        # AI Logic: 
        # 1. Be aggressive with Lichen to gain ground
        # 2. Upgrade Lichen -> Fern (Soil -> Loam) to push moisture
        
        # Phase 1: Plant Ferns on Soil to create Loam (The Pump)
        for x in range(grid_size):
            for y in range(grid_size):
                status_fern = sim.get_tile_status(x, y, "fern")
                if status_fern["valid"]:
                    sim.place_seed(x, y, "fern")
                    actions_taken += 1

        # Phase 2: Plant Lichen on Rock to expand (The Reach)
        for x in range(grid_size):
            for y in range(grid_size):
                status_lichen = sim.get_tile_status(x, y, "lichen")
                if status_lichen["valid"] and not status_lichen["has_plant"]:
                    sim.place_seed(x, y, "lichen")
                    actions_taken += 1
        
        events, result = sim.step()
        
        if result and result.get("victory"):
            print(f"✅ Stage 2 Clear in {tick} ticks!")
            victory = True
            break
            
    if not victory:
        print("❌ Stage 2 Failed to clear.")
        # Debug why
        print(f"Final Reach: {sim._calculate_reach()}")
        return

    print("\n🌟 ALL TESTS PASSED: Game is Feasible! 🌟")

if __name__ == "__main__":
    run_feasibility_test()
