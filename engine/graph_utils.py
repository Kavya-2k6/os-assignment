import networkx as nx

class ResourceAllocationGraph:

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_process(self, process_id):
        node_id = f'P_{process_id}'
        if not self.graph.has_node(node_id):
            self.graph.add_node(node_id, type='process', raw_id=process_id)

    def add_resource(self, resource_id, total_instances=1):
        node_id = f'R_{resource_id}'
        if not self.graph.has_node(node_id):
            self.graph.add_node(node_id, type='resource', raw_id=resource_id, instances=total_instances)

    def add_request_edge(self, process_id, resource_id):
        self.graph.add_edge(f'P_{process_id}', f'R_{resource_id}', edge_type='request')

    def add_allocation_edge(self, resource_id, process_id):
        self.graph.add_edge(f'R_{resource_id}', f'P_{process_id}', edge_type='allocation')

    def detect_cycle(self):
        try:
            return nx.find_cycle(self.graph, orientation='original')
        except nx.NetworkXNoCycle:
            return None

    def detect_deadlock(self):
        available = {}
        allocations = {}
        requests = {}
        for node, data in self.graph.nodes(data=True):
            if data['type'] == 'resource':
                allocated_count = sum((1 for u, v, k in self.graph.edges(data='edge_type') if u == node and k == 'allocation'))
                available[node] = data['instances'] - allocated_count
            elif data['type'] == 'process':
                allocations[node] = []
                requests[node] = []
        for u, v, edge_type in self.graph.edges(data='edge_type'):
            if edge_type == 'allocation':
                allocations[v].append(u)
            elif edge_type == 'request':
                requests[u].append(v)
        finished = {p: False for p in allocations.keys()}
        while True:
            progress = False
            for p in allocations.keys():
                if not finished[p]:
                    req_counts = {}
                    for r in requests[p]:
                        req_counts[r] = req_counts.get(r, 0) + 1
                    can_satisfy = True
                    for r, count in req_counts.items():
                        if count > available.get(r, 0):
                            can_satisfy = False
                            break
                    if can_satisfy:
                        for r in allocations[p]:
                            available[r] += 1
                        finished[p] = True
                        progress = True
            if not progress:
                break
        deadlock_nodes = [p for p, is_fin in finished.items() if not is_fin]
        deadlock_raw_ids = [self.graph.nodes[p]['raw_id'] for p in deadlock_nodes]
        return deadlock_raw_ids