import networkx as nx
from PyQt5.QtWidgets import QSizePolicy
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

class RAGCanvas(FigureCanvas):

    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        self.axes.set_axis_off()
        super(RAGCanvas, self).__init__(self.fig)
        self.setParent(parent)
        FigureCanvas.setSizePolicy(self, QSizePolicy.Expanding, QSizePolicy.Expanding)
        FigureCanvas.updateGeometry(self)

    def plot_graph(self, rag):
        self.axes.clear()
        self.axes.set_axis_off()
        if not rag or not rag.graph.nodes:
            self.draw()
            return
        G = rag.graph
        processes = [n for n, attr in G.nodes(data=True) if attr.get('type') == 'process']
        resources = [n for n, attr in G.nodes(data=True) if attr.get('type') == 'resource']
        if processes and resources:
            pos = nx.bipartite_layout(G, processes, align='horizontal')
        else:
            pos = nx.spring_layout(G)
        if processes:
            nx.draw_networkx_nodes(G, pos, nodelist=processes, ax=self.axes, node_color='lightblue', node_shape='o', node_size=800)
        if resources:
            nx.draw_networkx_nodes(G, pos, nodelist=resources, ax=self.axes, node_color='lightgreen', node_shape='s', node_size=800)
        nx.draw_networkx_labels(G, pos, ax=self.axes, font_weight='bold')
        alloc_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get('edge_type') == 'allocation']
        req_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get('edge_type') == 'request']
        if alloc_edges:
            nx.draw_networkx_edges(G, pos, edgelist=alloc_edges, ax=self.axes, edge_color='green', arrows=True, arrowstyle='-|>', arrowsize=20, width=2)
        if req_edges:
            nx.draw_networkx_edges(G, pos, edgelist=req_edges, ax=self.axes, edge_color='red', arrows=True, arrowstyle='-|>', style='dashed', arrowsize=20, width=2)
        process_patch = mpatches.Patch(color='lightblue', label='Process (o)')
        resource_patch = mpatches.Patch(color='lightgreen', label='Resource (s)')
        import matplotlib.lines as mlines
        alloc_line = mlines.Line2D([], [], color='green', marker='>', markersize=10, label='Allocation')
        req_line = mlines.Line2D([], [], color='red', marker='>', markersize=10, linestyle='dashed', label='Request')
        self.axes.legend(handles=[process_patch, resource_patch, alloc_line, req_line], loc='best', fontsize='small')
        self.draw()