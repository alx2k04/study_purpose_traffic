import traci
import sys
import os
import csv
import config
from fog_layer import Task, FogNode
from moheft_scheduler import MOHEFT

# --- MAPPINGS ---
LANES_BY_PHASE = {
    0: ["N_in_0", "N_in_1", "S_in_0", "S_in_1"], 
    2: ["E_in_0", "E_in_1", "W_in_0", "W_in_1"]
}

def get_next_smart_phase(current_phase):
    return 2 if current_phase == 0 else 0

def setup_infrastructure():
    nodes = []
    for i in range(config.T1_CONFIG["count"]):
        nodes.append(FogNode(f"T1_{i}", config.T1_CONFIG["freq"], 1, config.T1_CONFIG["delay"], config.T1_CONFIG["cost"], config.T1_CONFIG["power"]))
    for i in range(config.T2_CONFIG["count"]):
        nodes.append(FogNode(f"T2_{i}", config.T2_CONFIG["freq"], 2, config.T2_CONFIG["delay"], config.T2_CONFIG["cost"], config.T2_CONFIG["power"]))
    nodes.append(FogNode("T3_Cloud", config.T3_CONFIG["freq"], 3, config.T3_CONFIG["delay"], config.T3_CONFIG["cost"], config.T3_CONFIG["power"]))
    return nodes

def main():
    nodes = setup_infrastructure()
    log_file = "moheft_metrics.csv"
    
    with open(log_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Step", "Task_Lane", "Assigned_Node", "Tier", "Latency_sec", "Energy_J", "Cost_$"])

    if 'SUMO_HOME' in os.environ:
        tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
        sys.path.append(tools)
    else:
        sys.exit("Please declare environment variable 'SUMO_HOME'")

    try:
        # Save unique tripinfo file for MOHEFT
        traci.start(config.SUMO_CMD + ["--tripinfo-output", "tripinfo_MOHEFT.xml"])
        traci.trafficlight.setProgram(config.TLS_ID, "0")
    except Exception as e:
        sys.exit(f"Error: {e}")
        
    step = 0
    current_phase = 0    
    phase_timer = 0      
    yellow_timer = 0     
    next_phase_buffer = -1 
    
    traci.trafficlight.setPhase(config.TLS_ID, current_phase)

    while step < config.STEPS_TO_RUN:
        traci.simulationStep()
        step += 1
        
        if yellow_timer > 0:
            yellow_timer -= 1
            if yellow_timer == 0:
                current_phase = next_phase_buffer
                traci.trafficlight.setPhase(config.TLS_ID, current_phase)
                phase_timer = 0
                next_phase_buffer = -1
            continue 

        phase_timer += 1

        tasks = []
        lane_data_map = {}
        for lane in config.ALL_LANES:
            q = traci.lane.getLastStepHaltingNumber(lane)
            w = traci.lane.getWaitingTime(lane)
            lane_data_map[lane] = {'q': q, 'w': w}
            if q > 0:
                tasks.append(Task(lane, q, w))
        
        if tasks:
            # USE MOHEFT SCHEDULER
            scheduler = MOHEFT(nodes, tasks)
            best_ind, _ = scheduler.run()
            
            details = scheduler.get_schedule_details(best_ind)
            max_latency = 0
            with open(log_file, 'a', newline='') as f:
                writer = csv.writer(f)
                for d in details:
                    writer.writerow([step, d['task_id'], d['node_id'], d['tier'], f"{d['latency']:.4f}", f"{d['energy']:.4f}", f"{d['cost']:.4f}"])
                    if d['latency'] > max_latency:
                        max_latency = d['latency']

            delay_steps = int(max_latency * config.LATENCY_TO_STEPS_FACTOR)
            for _ in range(delay_steps):
                traci.simulationStep()
                step += 1
                phase_timer += 1 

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

        if switch_needed:
            next_green = get_next_smart_phase(current_phase)
            yellow_phase_index = current_phase + 1 
            traci.trafficlight.setPhase(config.TLS_ID, yellow_phase_index)
            traci.trafficlight.setPhaseDuration(config.TLS_ID, config.YELLOW_TIME)
            yellow_timer = config.YELLOW_TIME
            next_phase_buffer = next_green
        
    traci.close()
    print(f"MOHEFT Simulation Complete. Metrics logged to {log_file}")

if __name__ == "__main__":
    main()