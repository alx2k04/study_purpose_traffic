import traci
import sys
import os
import csv
import config
from fog_layer import Task, FogNode
from round_robin_scheduler import RoundRobin

# --- MAPPINGS ---
LANES_BY_PHASE = {
    0: ["N_in_0", "N_in_1", "S_in_0", "S_in_1"], 
    2: ["E_in_0", "E_in_1", "W_in_0", "W_in_1"]
}

def get_next_smart_phase(current_phase):
    return 2 if current_phase == 0 else 0

def setup_infrastructure():
    nodes = []
    # Tier 1
    for i in range(config.T1_CONFIG["count"]):
        nodes.append(FogNode(f"T1_{i}", config.T1_CONFIG["freq"], 1, config.T1_CONFIG["delay"], config.T1_CONFIG["cost"], config.T1_CONFIG["power"]))
    # Tier 2
    for i in range(config.T2_CONFIG["count"]):
        nodes.append(FogNode(f"T2_{i}", config.T2_CONFIG["freq"], 2, config.T2_CONFIG["delay"], config.T2_CONFIG["cost"], config.T2_CONFIG["power"]))
    # Tier 3
    nodes.append(FogNode("T3_Cloud", config.T3_CONFIG["freq"], 3, config.T3_CONFIG["delay"], config.T3_CONFIG["cost"], config.T3_CONFIG["power"]))
    return nodes

def main():
    nodes = setup_infrastructure()
    baseline_log = "baseline_metrics.csv"
    scheduler = RoundRobin(nodes) 
    
    with open(baseline_log, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Step", "Task_Lane", "Assigned_Node", "Tier", "Latency_sec", "Energy_J", "Cost_$"])

    if 'SUMO_HOME' in os.environ:
        tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
        sys.path.append(tools)
    else:
        sys.exit("Please declare environment variable 'SUMO_HOME'")

    try:
        traci.start(config.SUMO_CMD)
        traci.trafficlight.setProgram(config.TLS_ID, "0")
    except Exception as e:
        sys.exit(f"Error: {e}")
    
    # State Variables
    step = 0
    current_phase = 0    
    phase_timer = 0      
    yellow_timer = 0     
    next_phase_buffer = -1 
    
    traci.trafficlight.setPhase(config.TLS_ID, current_phase)

    while step < config.STEPS_TO_RUN:
        traci.simulationStep()
        step += 1
        
        # 1. Yellow Logic
        if yellow_timer > 0:
            yellow_timer -= 1
            if yellow_timer == 0:
                current_phase = next_phase_buffer
                traci.trafficlight.setPhase(config.TLS_ID, current_phase)
                phase_timer = 0
                next_phase_buffer = -1
            continue 

        phase_timer += 1

        # 2. Sensing
        tasks = []
        lane_data_map = {}
        for lane in config.ALL_LANES:
            q = traci.lane.getLastStepHaltingNumber(lane)
            w = traci.lane.getWaitingTime(lane)
            lane_data_map[lane] = {'q': q, 'w': w}
            if q > 0:
                tasks.append(Task(lane, q, w))
        
        # 3. Baseline Scheduling & DELAY INJECTION
        if tasks:
            schedule_map, makespan = scheduler.schedule(tasks)
            
            # Log
            with open(baseline_log, 'a', newline='') as f:
                writer = csv.writer(f)
                for task, node in schedule_map:
                    writer.writerow([step, task.id, node.id, node.tier, f"{node.get_total_delay(task.weight):.4f}", f"{node.get_energy(task.weight):.4f}", f"{node.get_cost(task.weight):.4f}"])

            # *** CRITICAL: Baseline gets penalized heavily for choosing Cloud ***
            delay_steps = int(makespan * config.LATENCY_TO_STEPS_FACTOR)
            for _ in range(delay_steps):
                traci.simulationStep()
                step += 1
                phase_timer += 1 

        # 4. Decision Making
        active_lanes = LANES_BY_PHASE[current_phase]
        active_queue = sum([lane_data_map[l]['q'] for l in active_lanes])
        
        other_phase = 2 if current_phase == 0 else 0
        other_lanes = LANES_BY_PHASE[other_phase]
        other_queue = sum([lane_data_map[l]['q'] for l in other_lanes])

        switch_needed = False
        if phase_timer >= config.MIN_GREEN:
            if phase_timer >= config.MAX_GREEN: switch_needed = True
            elif active_queue <= config.QUEUE_THRESHOLD: switch_needed = True
            elif other_queue > (active_queue + 2): switch_needed = True

        # 5. Actuation
        if switch_needed:
            next_green = get_next_smart_phase(current_phase)
            yellow_phase_index = current_phase + 1 
            traci.trafficlight.setPhase(config.TLS_ID, yellow_phase_index)
            traci.trafficlight.setPhaseDuration(config.TLS_ID, config.YELLOW_TIME)
            yellow_timer = config.YELLOW_TIME
            next_phase_buffer = next_green
        
    traci.close()
    print(f"Baseline Complete. Metrics: {baseline_log}")

if __name__ == "__main__":
    main()