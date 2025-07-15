from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGroupBox, QCheckBox, QHBoxLayout, QTextEdit, QLineEdit, QPushButton, QLabel
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from PyQt5.QtCore import Qt
from collections import OrderedDict, defaultdict
from datetime import datetime, timedelta
import matplotlib.dates as mdates
from matplotlib.dates import DateFormatter
from matplotlib.backend_bases import MouseEvent
from utils import PMProcess, PROCESS_COLORS

          

class ZoomableFigureCanvas(FigureCanvas):
    def __init__(self, figure):
        super().__init__(figure)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()
        
    def setWheelMinMax(self, xlim):
        self.xlim = xlim

    def wheelEvent(self, event):
        if not self.figure.axes: return 
        
        ax = self.figure.axes[0]  # 첫 번째 subplot만 줌 처리
        if ax is None:
            return

        factor = 0.9 if event.angleDelta().y() > 0 else 1.1
        xlim = ax.get_xlim()
        # ylim = ax.get_ylim()

        # 마우스 위치 → 캔버스 픽셀 좌표 → 데이터 좌표
        x_mouse = event.pos().x()
        y_mouse = event.pos().y()
        xdata, ydata = ax.transData.inverted().transform((x_mouse, y_mouse))
        
        min_x = xdata - (xdata - xlim[0]) * factor
        max_x = xdata + (xlim[1] - xdata) * factor
        dx = max_x - min_x
        
        if min_x < self.xlim[0] and max_x > self.xlim[1]:
            min_x = self.xlim[0]
            max_x = self.xlim[1]
        elif min_x < self.xlim[0]:
            min_x = self.xlim[0]
            max_x = min_x + dx
        elif max_x > self.xlim[1]:
            max_x = self.xlim[1]
            min_x = max_x - dx

        ax.set_xlim([min_x, max_x])

        self.draw()

class MatplotlibWidget(QWidget):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent)
        self.figure = Figure()
        self.canvas = ZoomableFigureCanvas(self.figure)
        
        self.status_bar = status_bar
        
        self.canvas.mpl_connect('motion_notify_event', self._on_move)
        self.canvas.mpl_connect('button_press_event', self.on_click)
        self.canvas.mpl_connect('button_release_event', self._on_release)
        self.on_time_selected = None  # 외부에서 연결할 콜백
        self.time_marker = None  # 빨간 선 객체
        self.mph_start_time_marker = None
        self.mph_end_time_marker = None
        
        self._is_dragging = False       # ← 여기 초기화
        self._press_xdata = None        # ← 여기 초기화

        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.addWidget(self.canvas, stretch=10)
        
        sub_layout = QHBoxLayout()
        
        self.checkbox_group = QGroupBox("Filter")
        sub_layout.addWidget(self.checkbox_group, stretch=5)
        self.checkbox_layout = QHBoxLayout()
        self.checkbox_group.setLayout(self.checkbox_layout)
        
        layout.addLayout(sub_layout, stretch=1)
        self.checkboxes = dict()
        
        

            
    def _on_move(self, event):
        if event.inaxes and event.xdata is not None and event.ydata is not None:
            x = mdates.num2date(event.xdata).strftime('%H:%M:%S')
            # y = round(event.ydata, 2)
            if self.status_bar:
                self.status_bar.showMessage(f"{x}")
        elif self.status_bar:
            self.status_bar.clearMessage()
                
            
    def on_click(self, event: MouseEvent):
        if self._is_dragging or not event.xdata: return 
        
        if event.inaxes and event.button == 3: # 그래프 내부
            self._is_dragging = True
            self._press_xdata = event.xdata
            return
        
        if event.inaxes is None or event.button != 1:
            return

        clicked_bar = None
        for bar in self.bars:
            if bar.contains(event)[0]:
                clicked_bar = bar
                break

        if clicked_bar is not None:
            # 모든 bar 테두리 초기화
            for b in self.bars:
                b.set_linewidth(0.1)
                b.set_edgecolor('black')

            # 클릭된 bar 강조
            clicked_bar.set_linewidth(1)
            clicked_bar.set_edgecolor('black')
            self.canvas.draw()

            # 클릭된 x값을 datetime으로 변환하고 콜백 호출
            xdata = mdates.num2date(event.xdata).replace(tzinfo=None)
            if self.on_time_selected:
                self.on_time_selected(xdata)
                    

    def _on_release(self, event):
        if not event.xdata: return
        
        if event.button == 3:
        
            ax = self.figure.axes[0]
            dx = self._press_xdata - event.xdata
            xlim = ax.get_xlim()
            original_dx = xlim[1] - xlim[0]
            
            if xlim[0] + dx < self.ax_xlim[0]:
                min_xlim = self.ax_xlim[0]
                max_xlim = min_xlim + original_dx
            elif xlim[1] + dx > self.ax_xlim[1]:
                max_xlim = self.ax_xlim[1]
                min_xlim = max_xlim - original_dx
            else:
                min_xlim = xlim[0] + dx
                max_xlim = xlim[1] + dx
            
            ax.set_xlim(min_xlim, max_xlim)
            self.canvas.draw_idle()
            
            self._is_dragging = False
            self._press_xdata = None
            
           
    def set_time_marker(self, time: datetime):
        ax = self.figure.axes[0]
        if self.time_marker:
            self.time_marker.remove()

        self.time_marker = ax.axvline(time, color='red', linestyle='--', linewidth=2, label='_current_time_')
        self.canvas.draw()
        
    
    def set_mph_start_time_marker(self, time: datetime):
        ax = self.figure.axes[0]
        if self.mph_start_time_marker:
            self.mph_start_time_marker.remove()

        self.mph_start_time_marker = ax.axvline(time, color='black', linewidth=2, label='mph_start_time')
        self.canvas.draw()
        
    def set_mph_end_time_marker(self, time: datetime):
        ax = self.figure.axes[0]
        if self.mph_end_time_marker:
            self.mph_end_time_marker.remove()

        self.mph_end_time_marker = ax.axvline(time, color='black', linewidth=2, label='mph_end_time')
        self.canvas.draw()
        
        
    def plot_by_wafer(self, pm):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        self.bars = []  # <- bar 객체들을 저장할 리스트 초기화

        wafer_data = OrderedDict((i + 1, []) for i in range(25))
        global_start_time = datetime.max
        global_end_time = datetime.min

        for PM_id, pm_info in pm.items():
            for record in pm_info.history:
                wafer_id = record.get("wafer")
                if wafer_id is None:
                    continue
                process = record["process"]
                start_time = record["start_time"]
                end_time = record["end_time"]

                global_start_time = min(global_start_time, start_time)
                global_end_time = max(global_end_time, end_time)
                wafer_data[wafer_id].append((PM_id, process, start_time, end_time))
            
        pm_colors = {
            "PM1": "#3B82F6",
            "PM2": "#10B981",
            "PM3": "#F59E0B",
            "PM4": "#EF4444",
            "PM5": "#8B5CF6",
        }

        yticks = []
        yticklabels = []
        used_pm = set()
        used_process = set()

        for i, (wafer_id, data) in enumerate(wafer_data.items()):
            for datum in data:
                pm_id, process, start, end = datum
                color = pm_colors.get(pm_id, '#999999')
                
                label = pm_id if pm_id not in used_pm else None
                if process == PMProcess.Main:
                    bar = ax.barh(
                        i,
                        end - start,
                        left=start,
                        color=color,
                        edgecolor='black',
                        lw=0.1,
                        label=label
                    )
                    self.bars.append(bar[0])  # <- barh는 Container, bar[0]이 실제 Rectangle
                    used_pm.add(pm_id)
                
                elif process == PMProcess.MainEnd:
                    label = "Process End" if "Process End" not in used_process else None
                    bar = ax.barh(
                        i,
                        end - start,
                        left=start,
                        color="#BBBBBB",  # 연한 회색 등으로 구분
                        edgecolor='black',
                        lw=0.1,
                        hatch='///',      # 선택적으로 무늬 추가
                        label=label
                    )
                    self.bars.append(bar[0])
                    used_process.add("Process End")

            yticks.append(i)
            yticklabels.append(wafer_id)

        ax.set_yticks(yticks)
        ax.set_yticklabels(yticklabels)
        ax.set_xlabel("Time")
        ax.set_title("Wafer Process Timeline")
        
        ax.set_xlim([global_start_time - timedelta(seconds=(global_end_time-global_start_time).total_seconds() // 20), global_end_time + timedelta(seconds=(global_end_time-global_start_time).total_seconds() // 20)])

        ax.xaxis_date()
        ax.xaxis.set_major_formatter(DateFormatter('%H:%M:%S'))
        self.figure.autofmt_xdate()
        

        sorted_values = sorted(list(used_pm) + list(used_process))
        handles, labels = ax.get_legend_handles_labels()
        sorted_handles_labels = sorted(zip(handles, labels), key=lambda x: sorted_values.index(x[1]))
        sorted_handles, sorted_labels = zip(*sorted_handles_labels)
        ax.legend(sorted_handles, sorted_labels, loc='upper right')
        
        # ax.legend()
        
        self.ax_xlim = ax.get_xlim()
        self.canvas.setWheelMinMax(self.ax_xlim)

        self.canvas.draw()


    def plot_by_pm(self, pm):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        self.bars = []  # <- bar 객체들을 저장할 리스트 초기화

        pm_data = OrderedDict((f"PM{i+1}", []) for i in range(5))
        global_start_time = datetime.max
        global_end_time = datetime.min

        for PM_id, pm_info in pm.items():
            for record in pm_info.history:
                if "end_time" not in record: continue
                process = record["process"]
                start_time = record["start_time"]
                end_time = record["end_time"]
                
                global_start_time = min(global_start_time, start_time)
                global_end_time = max(global_end_time, end_time)
                pm_data[PM_id].append((PM_id, process, start_time, end_time))
                

        yticks = []
        yticklabels = []
        used_process = set()

        for cb in self.checkboxes.values():
            cb.deleteLater()
        self.checkboxes.clear()


        process_bars = defaultdict(list)  # 공정별 bar 리스트

        for i, (PM_id, data) in enumerate(pm_data.items()):
            for datum in data:
                PM_id, process, start, end = datum
                color = PROCESS_COLORS.get(process, '#999999')
                label = process if process not in used_process else None
                bar = ax.barh(
                    i,
                    end - start,
                    left=start,
                    color=color,
                    lw=0.1,
                    edgecolor='black',
                    label=label
                )
                self.bars.append(bar[0])
                process_bars[process].append(bar[0])
                used_process.add(process)
                

            yticks.append(i)
            yticklabels.append(PM_id)
            
        for process, bars in process_bars.items():
            cb = QCheckBox(process.name)
            cb.setChecked(True)
            
            def toggle_visibility(state, bars=bars):
                for b in bars:
                    b.set_visible(state == Qt.Checked)
                self.canvas.draw()
            
            cb.stateChanged.connect(toggle_visibility)
            self.checkbox_layout.addWidget(cb)
            self.checkboxes[process.name] = cb


        ax.set_yticks(yticks)
        ax.set_yticklabels(yticklabels)
        ax.set_xlabel("Time")
        ax.set_title("PM Process Timeline")
        
        ax.set_xlim([global_start_time - timedelta(seconds=(global_end_time-global_start_time).total_seconds() // 20), global_end_time + timedelta(seconds=(global_end_time-global_start_time).total_seconds() // 20)])

        ax.xaxis_date()
        ax.xaxis.set_major_formatter(DateFormatter('%H:%M:%S'))
        self.figure.autofmt_xdate()
        ax.legend(loc='upper right')
        
        self.ax_xlim = ax.get_xlim()
        self.canvas.setWheelMinMax(self.ax_xlim)

        self.canvas.draw()
