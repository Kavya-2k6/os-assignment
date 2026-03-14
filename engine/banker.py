import numpy as np

class BankersAlgorithm:

    def __init__(self, available, max_matrices, allocation):
        self.available = np.array(available, dtype=int)
        self.max = np.array(max_matrices, dtype=int)
        self.allocation = np.array(allocation, dtype=int)
        self.need = self.max - self.allocation
        self.num_processes = self.max.shape[0]
        self.num_resources = self.available.shape[0]

    def is_safe(self, available=None, allocation=None, need=None):
        if available is None:
            available = self.available
        if allocation is None:
            allocation = self.allocation
        if need is None:
            need = self.need
        work = available.copy()
        finish = [False] * self.num_processes
        safe_sequence = []
        count = 0
        while count < self.num_processes:
            found = False
            for p in range(self.num_processes):
                if not finish[p] and np.all(need[p] <= work):
                    work += allocation[p]
                    finish[p] = True
                    safe_sequence.append(p)
                    found = True
                    count += 1
            if not found:
                return (False, [])
        return (True, safe_sequence)

    def request_resources(self, process_id, resource_requests):
        req_arr = np.array(resource_requests, dtype=int)
        if np.any(req_arr > self.need[process_id]):
            raise ValueError(f'Process {process_id} has exceeded its maximum claim.')
        if np.any(req_arr > self.available):
            return 'Unsafe'
        sim_available = self.available - req_arr
        sim_allocation = self.allocation.copy()
        sim_allocation[process_id] += req_arr
        sim_need = self.need.copy()
        sim_need[process_id] -= req_arr
        safe, _ = self.is_safe(sim_available, sim_allocation, sim_need)
        if safe:
            self.available = sim_available
            self.allocation = sim_allocation
            self.need = sim_need
            return 'Safe'
        else:
            return 'Unsafe'

    def get_state(self):
        return {'available': self.available.tolist(), 'max': self.max.tolist(), 'allocation': self.allocation.tolist(), 'need': self.need.tolist()}