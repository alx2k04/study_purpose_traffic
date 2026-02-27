import config
import random
import copy
import numpy as np

class Individual:
    def __init__(self):
        self.CInd = []
        self.fitness = float('inf')

class GA:
    def __init__(self, nodes, tasks):
        self.nodes = nodes
        self.tasks = tasks
        self.num_nodes = len(nodes)
        self.num_tasks = len(tasks)
        self.genome_length = self.num_tasks * self.num_nodes

    def initialize_population(self):
        """Randomly assigns each task to a node."""
        population = []
        for _ in range(config.K_POP_SIZE):
            ind = Individual()
            for _ in range(self.num_tasks):
                gene = [0] * self.num_nodes
                choice = random.randint(0, self.num_nodes - 1)
                gene[choice] = 1
                ind.CInd.extend(gene)
            population.append(ind)
        return population

    def evaluate_fitness(self, ind):
        """Standard Weighted Sum Fitness (Same as HybridQIGA)."""
        node_finish_times = [0.0] * self.num_nodes
        total_cost = 0
        total_energy = 0
        
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_nodes
            if 1 not in ind.CInd[start : start + self.num_nodes]: continue
            
            # Find assigned node
            node_idx = ind.CInd[start : start + self.num_nodes].index(1)
            node = self.nodes[node_idx]
            task = self.tasks[t_idx]
            
            # Calculate metrics
            delay = node.get_total_delay(task.weight)
            node_finish_times[node_idx] += delay
            total_cost += node.get_cost(task.weight)
            total_energy += node.get_energy(task.weight)
            
        makespan = max(node_finish_times)
        
        # Normalize
        norm_latency = makespan / 100.0  
        norm_energy = total_energy / 5000.0
        norm_cost = total_cost / 100.0
        
        return (config.W_LATENCY * norm_latency) + \
               (config.W_ENERGY * norm_energy) + \
               (config.W_COST * norm_cost)

    def selection(self, population):
        """Tournament Selection."""
        competitors = random.sample(population, 2)
        if competitors[0].fitness < competitors[1].fitness:
            return competitors[0]
        return competitors[1]

    def crossover(self, p1, p2):
        """Uniform Crossover per Task."""
        c1, c2 = Individual(), Individual()
        
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_nodes
            end = start + self.num_nodes
            
            # 50% chance to swap genes
            if random.random() < 0.5:
                c1.CInd.extend(p1.CInd[start:end])
                c2.CInd.extend(p2.CInd[start:end])
            else:
                c1.CInd.extend(p2.CInd[start:end])
                c2.CInd.extend(p1.CInd[start:end])
                
        return c1, c2

    def mutation(self, ind):
        """Random Resetting Mutation."""
        # 10% chance to mutate the individual
        if random.random() < 0.1:
            # Pick a random task to reassign
            t_idx = random.randint(0, self.num_tasks - 1)
            start = t_idx * self.num_nodes
            end = start + self.num_nodes
            
            # Reset gene
            ind.CInd[start:end] = [0] * self.num_nodes
            # Assign new random node
            new_node = random.randint(0, self.num_nodes - 1)
            ind.CInd[start + new_node] = 1
            
        return ind

    def run(self):
        population = self.initialize_population()
        
        # Initial Evaluate
        for ind in population:
            ind.fitness = self.evaluate_fitness(ind)
            
        population.sort(key=lambda x: x.fitness)
        best_overall = copy.deepcopy(population[0])
        
        for _ in range(config.K_GEN_SIZE):
            offspring = []
            
            # Elitism: Keep best
            offspring.append(copy.deepcopy(best_overall))
            
            while len(offspring) < config.K_POP_SIZE:
                p1 = self.selection(population)
                p2 = self.selection(population)
                c1, c2 = self.crossover(p1, p2)
                offspring.extend([self.mutation(c1), self.mutation(c2)])
            
            # Truncate and Evaluate
            population = offspring[:config.K_POP_SIZE]
            for ind in population:
                ind.fitness = self.evaluate_fitness(ind)
                if ind.fitness < best_overall.fitness:
                    best_overall = copy.deepcopy(ind)
                    
        return best_overall, best_overall.fitness

    def get_schedule_details(self, ind):
        """Helper for CSV logging."""
        details = []
        for t_idx in range(self.num_tasks):
            start = t_idx * self.num_nodes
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