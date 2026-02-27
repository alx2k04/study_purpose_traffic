import config

class Task:
    def __init__(self, lane_id, q_len, waiting_time):
        self.id = lane_id
        self.weight = config.BASE_TASK_SIZE + (q_len * config.COMPLEXITY_FACTOR)
        self.data_size = 500  # MB
        self.deadline = 30.0  # Seconds
        self.waiting_time = waiting_time

class FogNode:
    def __init__(self, node_id, frequency, tier, link_delay, cost, power):
        self.id = node_id
        self.frequency = frequency
        self.tier = tier
        self.link_delay = link_delay
        self.cost_per_sec = cost
        self.power_consumption = power # Watts

    def get_execution_time(self, task_weight):
        return task_weight / self.frequency

    def get_total_delay(self, task_weight):
        # Processing time + Network Latency
        return self.get_execution_time(task_weight) + self.link_delay

    def get_energy(self, task_weight):
        # Power * Execution Time
        return self.power_consumption * self.get_execution_time(task_weight)

    def get_cost(self, task_weight):
        # Cost Rate * Execution Time
        return self.cost_per_sec * self.get_execution_time(task_weight)