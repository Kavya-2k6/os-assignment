import copy
import numpy as np
from engine.banker import BankersAlgorithm
from engine.graph_utils import ResourceAllocationGraph

class DeadlockSimulator:

    def __init__(self):
        self.history = []
        self.current_step = -1

    def _save_state(self, state_dict):
        if self.current_step < len(self.history) - 1:
            self.history = self.history[:self.current_step + 1]
        self.history.append(copy.deepcopy(state_dict))
        self.current_step += 1

    def get_current_state(self):
        if 0 <= self.current_step < len(self.history):
            return copy.deepcopy(self.history[self.current_step])
        return None

    def step_forward(self):
        if self.current_step < len(self.history) - 1:
            self.current_step += 1
            return True
        return False

    def step_backward(self):
        if self.current_step > 0:
            self.current_step -= 1
            return True
        return False

    def apply_initial_state(self, available, max_matrices, allocation):
        state = {'num_processes': len(max_matrices), 'num_resources': len(available), 'available': available, 'max_matrices': max_matrices, 'allocation': allocation, 'requests': []}
        self.history = []
        self.current_step = -1
        self._save_state(state)

    def request_resources(self, process_id, resource_requests, force=False):
        current = self.get_current_state()
        if not current:
            return 'No State Formed'
        try:
            new_state = current
            if force:
                req_arr = np.array(resource_requests, dtype=int)
                available = np.array(current['available'], dtype=int)
                if np.any(req_arr > available):
                    for r_id, count in enumerate(resource_requests):
                        if count > 0:
                            new_state['requests'].append({'process': process_id, 'resource': r_id, 'count': count})
                    self._save_state(new_state)
                    return 'Blocked / Waiting (Forced)'
                else:
                    new_state['requests'] = [r for r in new_state['requests'] if r['process'] != process_id]
                    current['available'] = (available - req_arr).tolist()
                    current['allocation'][process_id] = (np.array(current['allocation'][process_id]) + req_arr).tolist()
                    self._save_state(current)
                    return 'Allocated (Forced)'
            else:
                banker = BankersAlgorithm(current['available'], current['max_matrices'], current['allocation'])
                result = banker.request_resources(process_id, resource_requests)
                if result == 'Safe':
                    new_state['requests'] = [r for r in new_state['requests'] if r['process'] != process_id]
                    new_state['available'] = banker.available.tolist()
                    new_state['allocation'] = banker.allocation.tolist()
                    self._save_state(new_state)
                    return 'Safe'
                else:
                    for r_id, count in enumerate(resource_requests):
                        if count > 0:
                            new_state['requests'].append({'process': process_id, 'resource': r_id, 'count': count})
                    self._save_state(new_state)
                    return 'Unsafe / Waiting'
        except ValueError as e:
            return str(e)

    def release_resources(self, process_id, release_counts):
        current = self.get_current_state()
        if not current:
            return False
        alloc = current['allocation'][process_id]
        for i, count in enumerate(release_counts):
            if count > alloc[i]:
                return f'Cannot release more than allocated for resource {i}'
        for i, count in enumerate(release_counts):
            current['allocation'][process_id][i] -= count
            current['available'][i] += count
        self._save_state(current)
        return 'Resources Released'

    def build_rag(self):
        state = self.get_current_state()
        if not state:
            return None
        rag = ResourceAllocationGraph()
        num_res = state['num_resources']
        num_proc = state['num_processes']
        total_resources = list(state['available'])
        for p_alloc in state['allocation']:
            for idx, count in enumerate(p_alloc):
                total_resources[idx] += count
        for r_id in range(num_res):
            rag.add_resource(r_id, total_resources[r_id])
        for p_id in range(num_proc):
            rag.add_process(p_id)
        for p_id, p_alloc in enumerate(state['allocation']):
            for r_id, count in enumerate(p_alloc):
                for _ in range(count):
                    rag.add_allocation_edge(r_id, p_id)
        for req in state['requests']:
            p_id = req['process']
            r_id = req['resource']
            count = req['count']
            for _ in range(count):
                rag.add_request_edge(p_id, r_id)
        return rag