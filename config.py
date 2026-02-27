import os

# --- SUMO Configuration ---
# ADDED "--seed", "42" to ensure identical traffic for all algorithms
SUMO_CMD = ["sumo-gui", "-c", "cross.sumocfg", "--start", "--seed", "42"] 
STEPS_TO_RUN = 3600  
TLS_ID = "C"         

# --- Traffic Light Constraints ---
MIN_GREEN = 10       
MAX_GREEN = 50       
YELLOW_TIME = 3      
QUEUE_THRESHOLD = 4  
ALL_LANES = ["N_in_0", "N_in_1", "S_in_0", "S_in_1", "E_in_0", "E_in_1", "W_in_0", "W_in_1"]

# --- 3-Tier Infrastructure Specs ---
# Tier 3 (Cloud) has HIGH delay (500ms) to force penalty
T1_CONFIG = {"count": 4, "freq": 1.8e9, "delay": 0.002, "cost": 1, "power": 5}
T2_CONFIG = {"count": 2, "freq": 2.66e9, "delay": 0.020, "cost": 3, "power": 20}
T3_CONFIG = {"count": 1, "freq": 3.2e9, "delay": 0.500, "cost": 10, "power": 100}

# --- Task & Optimization ---
BASE_TASK_SIZE = 60 * 10**6  
COMPLEXITY_FACTOR = 10 * 10**6 

# 0.5s Latency * 20 = 10 Seconds of Delay (Severe Penalty)
LATENCY_TO_STEPS_FACTOR = 20.0 

# Optimization Weights
W_ENERGY = 0.1
W_LATENCY = 0.8
W_COST = 0.1

# Performance Parameters
K_POP_SIZE = 8
K_GEN_SIZE = 5
ALPHA = 0.05 * 3.14159 

# Logging
METRICS_LOG_FILE = "scheduler_metrics.csv"
BASELINE_LOG_FILE = "baseline_metrics.csv"