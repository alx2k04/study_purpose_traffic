# round_robin_scheduler.py
import config

class RoundRobin:
    def __init__(self, fog_nodes):
        self.fog_nodes = fog_nodes
        self.num_nodes = len(fog_nodes)
        self.current_idx = 0  # State to remember the last assigned node

    def schedule(self, tasks):
        """
        Assigns tasks sequentially (Node 0 -> Node 1 -> ... -> Node 6 -> Node 0).
        Maintains state across simulation steps to ensure Tier 3 is used.
        """
        schedule_map = []
        node_finish_times = [0.0] * self.num_nodes
        
        for task in tasks:
            # Assign task to the current node index
            node = self.fog_nodes[self.current_idx]
            schedule_map.append((task, node))
            
            # Calculate metrics for the return (makespan logic)
            processing_time = node.get_total_delay(task.weight)
            node_finish_times[self.current_idx] += processing_time
            
            # Move to next node (wrapping around)
            self.current_idx = (self.current_idx + 1) % self.num_nodes
            
        makespan = max(node_finish_times) if node_finish_times else 0
        return schedule_map, makespan