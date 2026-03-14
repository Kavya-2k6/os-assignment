import sys
import numpy as np
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtCore import Qt
from engine.simulator import DeadlockSimulator
from views.canvas import RAGCanvas
from ui.main_window import MainWindowUI

class MainWindow(MainWindowUI):

    def __init__(self):
        super(MainWindow, self).__init__()
        self.simulator = DeadlockSimulator()
        self.canvas = RAGCanvas(self)
        self.canvas_layout.addWidget(self.canvas)
        self.bind_signals()
        self._load_sample_data()

    def _load_sample_data(self):
        available = [3, 3, 2]
        max_matrices = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
        allocation = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
        self.simulator.apply_initial_state(available, max_matrices, allocation)
        self.update_ui()

    def bind_signals(self):
        self.btn_add_resource.clicked.connect(self.on_add_resource)
        self.btn_add_process.clicked.connect(self.on_add_process)
        self.btn_request.clicked.connect(self.on_request_resources)
        self.btn_release.clicked.connect(self.on_release_resources)
        self.btn_step_forward.clicked.connect(self.on_step_forward)
        self.btn_step_back.clicked.connect(self.on_step_backward)
        self.btn_reset.clicked.connect(self.on_reset)
        self.btn_detect_deadlock.clicked.connect(self.on_detect_deadlock)

    def on_add_resource(self):
        try:
            r_id = self.spin_res_id.value()
            instances = self.spin_res_instances.value()
            state = self.simulator.get_current_state()
            if not state:
                return
            avail = list(state['available'])
            avail.append(instances)
            max_m = [list(r) + [0] for r in state['max_matrices']]
            alloc_m = [list(r) + [0] for r in state['allocation']]
            self.simulator.apply_initial_state(avail, max_m, alloc_m)
            self.update_ui()
            self.update_status(f'Added Resource R{len(avail) - 1} with {instances} instances', 'blue')
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Error', f'Failed to add resource: {e}')

    def on_add_process(self):
        try:
            max_claim_str = self.txt_max_claim.text()
            claims = [int(x.strip()) for x in max_claim_str.split(',') if x.strip()]
            state = self.simulator.get_current_state()
            if not state:
                return
            num_res = state['num_resources']
            if len(claims) != num_res:
                QtWidgets.QMessageBox.warning(self, 'Invalid Request', f'Process must specify exactly {num_res} max claims.')
                return
            avail = list(state['available'])
            max_m = list(state['max_matrices'])
            alloc_m = list(state['allocation'])
            max_m.append(claims)
            alloc_m.append([0] * num_res)
            self.simulator.apply_initial_state(avail, max_m, alloc_m)
            self.update_ui()
            self.update_status(f'Added Process P{len(max_m) - 1}', 'blue')
            self.txt_max_claim.clear()
        except ValueError:
            QtWidgets.QMessageBox.warning(self, 'Format Error', 'Max claims must be comma-separated integers.')
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Error', f'Failed to add process: {e}')

    def on_step_forward(self):
        if self.simulator.step_forward():
            self.update_ui()

    def on_step_backward(self):
        if self.simulator.step_backward():
            self.update_ui()

    def on_reset(self):
        self.simulator.apply_initial_state([], [], [])
        self.update_ui()
        self.update_status('System Reset', 'black')

    def on_request_resources(self):
        try:
            p_id = self.spin_action_pid.value()
            r_id = self.spin_action_rid.value()
            qty = self.spin_action_qty.value()
            force_allocation = self.chk_bypass_banker.isChecked()
            state = self.simulator.get_current_state()
            if not state:
                return
            num_res = state['num_resources']
            if r_id >= num_res:
                QtWidgets.QMessageBox.warning(self, 'Invalid Resource', f'Resource ID must be < {num_res}')
                return
            req_arr = [0] * num_res
            req_arr[r_id] = qty
            result = self.simulator.request_resources(p_id, req_arr, force=force_allocation)
            self.update_ui()
            if result == 'Safe':
                self.update_status('Safe State - Request Granted', 'green')
            elif result == 'Allocated (Forced)':
                self.update_status('Unsafe Simulation - Banker Bypassed', 'purple')
            elif 'Waiting (Forced)' in result:
                self.update_status('Not Enough Resources - Waiting (Banker Bypassed)', 'orange')
            else:
                self.update_status('Unsafe State - Request Blocked/Waiting', 'orange')
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Error', f'Could not process request:\n{str(e)}')

    def on_release_resources(self):
        try:
            p_id = self.spin_action_pid.value()
            r_id = self.spin_action_rid.value()
            qty = self.spin_action_qty.value()
            state = self.simulator.get_current_state()
            if not state:
                return
            num_res = state['num_resources']
            if r_id >= num_res:
                QtWidgets.QMessageBox.warning(self, 'Invalid Resource', f'Resource ID must be < {num_res}')
                return
            rel_arr = [0] * num_res
            rel_arr[r_id] = qty
            result = self.simulator.release_resources(p_id, rel_arr)
            if 'Cannot' in str(result):
                QtWidgets.QMessageBox.warning(self, 'Invalid Release', str(result))
            else:
                self.update_ui()
                self.update_status('Resources Released', 'blue')
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Error', f'Could not process release:\n{str(e)}')

    def on_detect_deadlock(self):
        rag = self.simulator.build_rag()
        if not rag:
            return
        cycles = rag.detect_cycle()
        deadlocked_nodes = rag.detect_deadlock()
        msg = QtWidgets.QMessageBox(self)
        msg.setWindowTitle('Deadlock Diagnostic Report')
        text = f"Cycle detected in RAG? {('Yes' if cycles else 'No')}\n\n"
        if deadlocked_nodes:
            text += f"Deadlock Confirmed!\nDeadlocked Processes: {', '.join(map(str, deadlocked_nodes))}"
            msg.setIcon(QtWidgets.QMessageBox.Critical)
            self.update_status('System Deadlocked', 'red')
        else:
            text += 'System is definitively deadlock-free.'
            msg.setIcon(QtWidgets.QMessageBox.Information)
        msg.setText(text)
        msg.exec_()

    def _populate_table(self, table, data_matrix, headers=None):
        table.clearContents()
        data = np.atleast_2d(data_matrix)
        rows, cols = data.shape
        table.setRowCount(rows)
        table.setColumnCount(cols)
        if headers:
            table.setHorizontalHeaderLabels(headers)
        else:
            table.setHorizontalHeaderLabels([f'R{i}' for i in range(cols)])
        table.setVerticalHeaderLabels([f'P{i}' for i in range(rows)])
        for r in range(rows):
            for c in range(cols):
                item = QtWidgets.QTableWidgetItem(str(data[r, c]))
                item.setTextAlignment(np.atleast_1d(Qt.AlignCenter)[0])
                table.setItem(r, c, item)

    def update_ui(self):
        state = self.simulator.get_current_state()
        if not state:
            return
        max_m = np.array(state['max_matrices'])
        alloc_m = np.array(state['allocation'])
        need_m = max_m - alloc_m
        avail_m = np.array(state['available'])
        self._populate_table(self.table_max, max_m)
        self._populate_table(self.table_alloc, alloc_m)
        self._populate_table(self.table_need, need_m)
        self._populate_table(self.table_avail, [avail_m])
        self.table_avail.setVerticalHeaderLabels(['Inst.'])
        self.update_canvas()

    def update_canvas(self):
        rag = self.simulator.build_rag()
        self.canvas.plot_graph(rag)
if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())