from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import sys
import random
from collections import defaultdict
from utils import Task, PMProcess

class MatplotlibWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

    def plot_example(self):
        ax = self.figure.add_subplot(111)
        x = list(range(10))
        y = [random.randint(0, 10) for _ in range(10)]
        ax.plot(x, y, label='Example')
        ax.legend()
        self.canvas.draw()
        
    def plot_gantt(self, lot_log):
        ax = self.figure.add_subplot(111)
        tasks = defaultdict(list)
        
        for i, (date_time, job_list) in enumerate(self.lot_log.items()):
            for job in job_list:
                task = job.get("task", None)
                recipe = job.get("recipe", "")
                slot_list = job.get("slot_list", [])
                process = job.get("process", PMProcess.Standby)
                LP_ID = job.get("LP", None)
                Wafer_ID = job.get("Wafer", 0)
                Module_ID = job.get("position", None)
                if Module_ID:
                    Module_Name = re.match("[A-z]+", Module_ID).group(0)
                TM_ID = job.get("TM", None)
                ARM_ID = job.get("ARM", None)
                


        yticks = []
        ylabels = []

        for i, (label, bars) in enumerate(tasks):
            ax.broken_barh(bars, (i * 10, 9), facecolors='tab:blue')
            yticks.append(i * 10 + 5)
            ylabels.append(label)

        ax.set_yticks(yticks)
        ax.set_yticklabels(ylabels)
        ax.set_xlabel('Time')
        ax.set_title('Gantt Chart Example')
        self.canvas.draw()