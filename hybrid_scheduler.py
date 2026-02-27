import numpy as np
import copy
import random
import config

class Individual:
    def __init__(self):
        self.CInd = []
        self.fitness = float('inf')

class SHybridQIGA:
    def __init__(self, nodes, tasks):
        self.nodes = nodes
        self.tasks = tasks
        self.num_resources = len(nodes)
        self.num_tasks = len(tasks)
        self.genome_length = self.num_tasks * self.num_resources
        # Initialize Q-bits in superposition
        self.q_pop = [np.array([[1/np.sqrt(2)], [1/np.sqrt(2)]]) for _ in range(self.genome_length)]

    def _measure(self):
        ind = Individual()
        for i in range(0, self.genome_length, self.num_resources):
            task_qubits = self.q_pop[i : i + self.num_resources]
            probs = np.array([np.abs(q[1][0])**2 for q in task_qubits]).flatten()
            
            if probs.sum() == 0:
                probs = np.ones(len(probs)) / len(probs)
            else:
                probs /= probs.sum()
                
            choice = np.random.choice(len(probs), p=probs)
            gene = [0] * self.num_resources
            gene[choice] = 1
            ind.CInd.extend(gene)
        return ind

    def repair_population(self, ind):
        """Moves tasks from high-latency Cloud to low-latency Fog if needed."""
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_resources
            # Find assigned node
            if 1 in ind.CInd[start : start + self.num_resources]:
                res_idx = np.argmax(ind.CInd[start : start + self.num_resources])
            else:
                res_idx = random.randint(0, self.num_resources - 1)
                ind.CInd[start + res_idx] = 1

            node = self.nodes[res_idx]
            task = self.tasks[t_idx]
            
            total_delay = node.get_total_delay(task.weight)
            
            # If deadline violation and on Tier 3, try to move to Tier 1
            if total_delay > task.deadline and node.tier == 3:
                t1_indices = [i for i, n in enumerate(self.nodes) if n.tier == 1]
                if t1_indices:
                    new_idx = random.choice(t1_indices)
                    ind.CInd[start + res_idx] = 0
                    ind.CInd[start + new_idx] = 1
        return ind

    def evaluate_fitness(self, ind):
        node_finish_times = [0.0] * self.num_resources
        total_cost = 0
        total_energy = 0
        
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_resources
            if 1 not in ind.CInd[start : start + self.num_resources]: continue
            
            res_idx = np.argmax(ind.CInd[start : start + self.num_resources])
            node = self.nodes[res_idx]
            task = self.tasks[t_idx]
            
            delay = node.get_total_delay(task.weight)
            node_finish_times[res_idx] += delay
            total_cost += node.get_cost(task.weight)
            total_energy += node.get_energy(task.weight)
            
        makespan = max(node_finish_times)
        
        norm_latency = makespan / 100.0  
        norm_energy = total_energy / 5000.0
        norm_cost = total_cost / 100.0
        
        return (config.W_LATENCY * norm_latency) + \
               (config.W_ENERGY * norm_energy) + \
               (config.W_COST * norm_cost)

    def _apply_quantum_gate(self, best_ind):
        for i in range(self.genome_length):
            alpha = self.q_pop[i][0][0]
            beta = self.q_pop[i][1][0]
            target = best_ind.CInd[i]
            
            theta = 0
            if target == 1 and abs(alpha) > abs(beta):
                theta = config.ALPHA
            elif target == 0 and abs(alpha) < abs(beta):
                theta = -config.ALPHA
            
            rot = np.array([[np.cos(theta), -np.sin(theta)],
                            [np.sin(theta), np.cos(theta)]])
            self.q_pop[i] = np.dot(rot, self.q_pop[i])

    def get_schedule_details(self, ind):
        details = []
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_resources
            if 1 in ind.CInd[start : start + self.num_resources]:
                res_idx = np.argmax(ind.CInd[start : start + self.num_resources])
                node = self.nodes[res_idx]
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

    def run(self):
        best_overall = None
        best_val = float('inf')
        no_improvement_count = 0
        
        for _ in range(config.K_GEN_SIZE):
            pop = [self.repair_population(self._measure()) for _ in range(config.K_POP_SIZE)]
            
            gen_best_val = float('inf')
            
            for ind in pop:
                ind.fitness = self.evaluate_fitness(ind)
                if ind.fitness < best_val:
                    best_val = ind.fitness
                    best_overall = copy.deepcopy(ind)
                
                if ind.fitness < gen_best_val:
                    gen_best_val = ind.fitness

            # PERFORMANCE FIX: Early Stopping
            # If this generation didn't beat the overall best significantly, increment counter
            if gen_best_val >= best_val:
                no_improvement_count += 1
            else:
                no_improvement_count = 0
            
            # Stop if no improvement for 3 generations
            if no_improvement_count >= 3:
                break
            
            self._apply_quantum_gate(best_overall)
            
        return best_overall, best_val