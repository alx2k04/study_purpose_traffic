import config
import numpy as np

class MOHEFT:
    def __init__(self, nodes, tasks):
        self.nodes = nodes
        self.tasks = tasks
        self.num_nodes = len(nodes)
        self.num_tasks = len(tasks)
        
        # 1. Sort Tasks by Deadline (Earliest Deadline First)
        # This is the core heuristic of MOHEFT
        self.tasks.sort(key=lambda t: t.deadline)

    def run(self):
        # Mock Individual class to maintain compatibility with main_controller
        class Individual:
            def __init__(self, length):
                self.CInd = [0] * length
                self.fitness = 0

        best_ind = Individual(self.num_tasks * self.num_nodes)
        
        # Track when each node will be free (Cumulative Finish Time)
        node_finish_times = {node.id: 0.0 for node in self.nodes}

        # 2. Greedy Construction Loop
        for t_idx, task in enumerate(self.tasks):
            candidates = []

            # A. Evaluate Task on EVERY Node
            for n_idx, node in enumerate(self.nodes):
                # Calculate Execution Time
                exec_time = task.weight / node.frequency
                
                # Earliest Start Time = Max(Node Free Time, Task Arrival Time)
                # We assume Task Arrival is 0 for this batch
                start_time = node_finish_times[node.id]
                
                # Finish Time = Start + Exec + Network Delay
                finish_time = start_time + exec_time + node.link_delay
                
                # Calculate Metrics
                energy = node.get_energy(task.weight)
                cost = node.get_cost(task.weight)
                
                candidates.append({
                    'node_idx': n_idx,
                    'node_id': node.id,
                    'latency': finish_time, # MOHEFT minimizes Finish Time, not just processing
                    'energy': energy,
                    'cost': cost
                })

            # B. Local Normalization (Relative quality among these specific options)
            lats = [c['latency'] for c in candidates]
            engs = [c['energy'] for c in candidates]
            csts = [c['cost'] for c in candidates]
            
            min_l, max_l = min(lats), max(lats)
            min_e, max_e = min(engs), max(engs)
            min_c, max_c = min(csts), max(csts)
            
            # Avoid division by zero
            range_l = max_l - min_l if max_l > min_l else 1.0
            range_e = max_e - min_e if max_e > min_e else 1.0
            range_c = max_c - min_c if max_c > min_c else 1.0

            # C. Pick Best Node
            best_node_idx = -1
            best_score = float('inf')

            for c in candidates:
                norm_l = (c['latency'] - min_l) / range_l
                norm_e = (c['energy'] - min_e) / range_e
                norm_c = (c['cost'] - min_c) / range_c
                
                # Weighted Sum (Lower is Better)
                score = (norm_l * config.W_LATENCY) + \
                        (norm_e * config.W_ENERGY) + \
                        (norm_c * config.W_COST)
                
                if score < best_score:
                    best_score = score
                    best_node_idx = c['node_idx']

            # D. Assign to Individual (One-Hot Encoding)
            start_bit = t_idx * self.num_nodes
            best_ind.CInd[start_bit + best_node_idx] = 1
            
            # E. Update Node's Finish Time (It is now busy until this time)
            # We must find the candidate dict to get the exact finish time we calculated
            chosen_candidate = next(c for c in candidates if c['node_idx'] == best_node_idx)
            node_finish_times[chosen_candidate['node_id']] = chosen_candidate['latency']

        return best_ind, 0 # Return 0 fitness as it's not iterative

    def get_schedule_details(self, ind):
        """Helper to format results for the main controller CSV logging."""
        details = []
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_nodes
            # Find which node was assigned (index of the '1' bit)
            if 1 in ind.CInd[start : start + self.num_nodes]:
                node_idx = ind.CInd[start : start + self.num_nodes].index(1)
                node = self.nodes[node_idx]
                task = self.tasks[t_idx]
                
                details.append({
                    "task_id": task.id,
                    "node_id": node.id,
                    "tier": node.tier,
                    "latency": node.get_total_delay(task.weight),
                    "energy": node.get_energy(task.weight),
                    "cost": node.get_cost(task.weight)
                })
        return details