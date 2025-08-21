from collections import OrderedDict
import sys
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QListWidget, QHBoxLayout, QFileDialog, QMessageBox, QSlider, QLabel, QLineEdit, QDialog, QSizePolicy, QStatusBar, QTabWidget, QGroupBox
from glob import glob

from EtcherView import EtcherView
from EtcherController import EtcherController
from EtcherSystem import EtcherSystem  # 기존 코드에서 사용한 분석 클래스
from GraphView import MatplotlibWidget
from datetime import datetime, timedelta

from utils import PMProcess


class EtcherMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("반도체 에칭 장비 애니메이션")
        self.resize(1920, 1200)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # View
        self.replay_view = EtcherView()
        self.replay_view.setSceneRect(0, 0, 600, 800)
        
        self.plot_layout = QVBoxLayout()

        # Graph
        self.plot_tabs = QTabWidget()
        
        self.wafer_tab = MatplotlibWidget(status_bar=self.status_bar)
        self.wafer_tab.on_time_selected = self.jump_to_time
        self.plot_tabs.addTab(self.wafer_tab, "Wafer 기준")
        
        self.pm_tab = MatplotlibWidget(status_bar=self.status_bar)
        self.pm_tab.on_time_selected = self.jump_to_time
        self.plot_tabs.addTab(self.pm_tab, "PM 기준")
        
        self.mph_layout = QVBoxLayout()
        self.mph_group = QGroupBox("MPH 계산")
        self.setup_mph_layout()
        
        self.mph_start_time = datetime.min
        self.mph_end_time = datetime.max
        
        self.plot_layout.addWidget(self.plot_tabs)
        self.plot_layout.addLayout(self.mph_layout)
        
        

        # Folder List & Buttons
        self.folder_list = QListWidget()
        self.folder_list.setFixedHeight(105)
        self.add_button = QPushButton("폴더 추가")
        self.remove_button = QPushButton("선택 삭제")
        self.clear_button = QPushButton("전체 삭제")
        self.load_button = QPushButton("Load")

        self.add_button.clicked.connect(self.add_folder)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear_all)
        self.load_button.clicked.connect(self.load_lotdata)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.add_button)
        button_layout.addWidget(self.remove_button)
        button_layout.addWidget(self.clear_button)

        # Slider & Controls
        self.slider = QSlider()
        self.slider.setOrientation(Qt.Horizontal)

        self.play_button = QPushButton("▶")
        self.play_button.setCheckable(True)
        self.play_button.setFixedWidth(40)
        self.play_button.clicked.connect(self.toggle_animation)
        self.play_button.setEnabled(False)

        self.speed_input = QLineEdit("1")
        self.speed_input.setFixedWidth(40)
        self.speed_input.editingFinished.connect(self.update_speed)

        self.time_label = QLabel("00:00:00")

        control_layout = QHBoxLayout()
        control_layout.addWidget(self.play_button)
        control_layout.addWidget(self.speed_input)
        control_layout.addWidget(self.time_label)

        # Layouts
        layout = QVBoxLayout()
        main_layout = QHBoxLayout()
        main_layout.addWidget(self.replay_view, stretch=4)
        main_layout.addLayout(self.plot_layout, stretch=6)
        layout.addLayout(main_layout)
        layout.addWidget(self.folder_list)
        layout.addLayout(button_layout)
        layout.addWidget(self.load_button)
        layout.addWidget(self.slider)
        layout.addLayout(control_layout)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Controller
        self.controller = EtcherController(
            self.replay_view, self.slider, self.time_label, self.speed_input, self.play_button
        )
        self.slider.valueChanged.connect(self.slider_changed)
        
        self.current_time = datetime.min


    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, 
            "폴더 선택", 
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )

        if not folder:
            return

        if not glob(f"{folder}/**/lotdata.log", recursive=True):
            msg = QMessageBox(self)
            msg.setWindowTitle("알림")
            msg.setText("폴더 내에 lotdata.log가 존재하지 않습니다.")
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec()
            self.update_buttons()
            return

        if not any(folder == self.folder_list.item(i).text() for i in range(self.folder_list.count())):
            self.folder_list.addItem(folder)

        self.update_buttons()

    def remove_selected(self):
        for item in self.folder_list.selectedItems():
            self.folder_list.takeItem(self.folder_list.row(item))
        self.update_buttons()

    def clear_all(self):
        self.folder_list.clear()
        self.update_buttons()

    def update_buttons(self):
        has_items = self.folder_list.count() > 0
        has_selection = len(self.folder_list.selectedItems()) > 0
        self.remove_button.setEnabled(has_selection)
        self.clear_button.setEnabled(has_items)

    def load_lotdata(self):
        self.vm_etcher = EtcherSystem()
        lotdata_paths = []
        
        total_items = self.folder_list.count()
        
        loading_dialog = QDialog(self)
        loading_dialog.setWindowTitle("Loading")
        loading_dialog.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
        loading_dialog.setModal(True)
        
        layout = QVBoxLayout()
        label = QLabel("로딩 중입니다...")
        label.setWindowIconText("Loading")
        layout.addWidget(label)
        loading_dialog.setLayout(layout)
        loading_dialog.show()
        QApplication.processEvents()  # 다이얼로그 바로 띄우기

        for i in range(total_items):
            folder = self.folder_list.item(i).text()
            for lotdata_path in glob(f"{folder}/**/lotdata.log", recursive=True):
                lotdata_paths.append(lotdata_path)
                self.vm_etcher.load(lotdata_path)

        if not lotdata_paths:
            loading_dialog.close()
            QMessageBox.information(self, "Error", f"lotdata.log가 있는 경로를 먼저 선택해주십시오.")
            return False
        
        self.vm_etcher.apply_log()
        history = self.vm_etcher.get_history()
        self.controller.load_history(history)
        self.play_button.setEnabled(True)
        
        
        wafer_history = {}
        for LP_id in self.vm_etcher.LP:
            wafer_history[LP_id] = self.vm_etcher.LP[LP_id].get_history()

        self.wafer_tab.plot_by_wafer(wafer_history)
        self.pm_tab.plot_by_pm(self.vm_etcher.PM)
        
        self.current_time = self.controller.history[0]["date_time"]
        
        self.pm_data = []
            
        for PM_id, pm_info in self.vm_etcher.PM.items():
            for record in pm_info.history:
                if "end_time" not in record: continue
                process = record["process"]
                start_time = record["start_time"]
                end_time = record["end_time"]
                
                if process == PMProcess.Main:
                    self.pm_data.append((PM_id, process, start_time, end_time))
                    
        self.pm_data.sort(key=lambda x:x[2])
        
        self.global_process_start_time = self.pm_data[0][2]
        self.global_process_end_time = self.pm_data[-1][3]
        
        self.mph_start_time =  self.global_process_start_time
        self.mph_end_time = self.global_process_end_time
        

        
        self.update_mph()
        
        loading_dialog.close()
        QMessageBox.information(self, "Load", f"Log load 완료!\n {'\n'.join(lotdata_paths)}")
        return True
    
    
    def setup_mph_layout(self):
        self.mph_layout = QVBoxLayout()

        # ───── Start, End, MPH 한 줄 배치 ─────
        time_line_layout = QHBoxLayout()

        # Start
        start_label = QLabel("Start:")
        self.mph_start_time_text = QLabel("00:00:00")
        self.mph_start_time_text.setFixedWidth(70)
        self.mph_start_set_button = QPushButton("Set")
        self.mph_start_set_button.setFixedWidth(40)
        self.mph_start_set_button.clicked.connect(self.set_mph_start_time)

        # End
        end_label = QLabel("End:")
        self.mph_end_time_text = QLabel("00:00:00")
        self.mph_end_time_text.setFixedWidth(70)
        self.mph_end_set_button = QPushButton("Set")
        self.mph_end_set_button.setFixedWidth(40)
        self.mph_end_set_button.clicked.connect(self.set_mph_end_time)

        # MPH
        self.mph_value = QLabel("MPH: 0")
        self.mph_value.setFont(QFont("Arial", 16, QFont.Bold))
        self.mph_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        # self.mph_value.setFixedWidth(120)

        # 배치
        time_line_layout.addWidget(start_label)
        time_line_layout.addWidget(self.mph_start_time_text)
        time_line_layout.addWidget(self.mph_start_set_button)
        time_line_layout.addSpacing(10)
        time_line_layout.addWidget(end_label)
        time_line_layout.addWidget(self.mph_end_time_text)
        time_line_layout.addWidget(self.mph_end_set_button)
        time_line_layout.addStretch()
        time_line_layout.addWidget(self.mph_value)

        # ───── Duration 한 줄 별도 ─────
        duration_layout = QHBoxLayout()
        self.mph_diff_time = QLabel("Duration: 00:00:00")
        duration_layout.addWidget(self.mph_diff_time)
        duration_layout.addStretch()

        # 전체 레이아웃 추가
        self.mph_layout.addLayout(time_line_layout)
        self.mph_layout.addLayout(duration_layout)
    
    
    def set_mph_start_time(self):
        self.mph_start_time = self.current_time
        self.mph_end_time = max(self.mph_start_time, self.mph_end_time)
        
        self.mph_start_time_text.setText(self.mph_start_time.strftime("%H:%M:%S"))
        self.mph_end_time_text.setText(self.mph_end_time.strftime("%H:%M:%S"))
        
        self.update_mph()
                    
    
    def set_mph_end_time(self):
        self.mph_end_time = self.current_time
        self.mph_start_time = min(self.mph_start_time, self.mph_end_time)
        
        self.mph_start_time_text.setText(self.mph_start_time.strftime("%H:%M:%S"))
        self.mph_end_time_text.setText(self.mph_end_time.strftime("%H:%M:%S"))
        
        self.update_mph()
        
        
    def update_mph(self):
        self.mph_start_time = max(self.global_process_start_time, self.mph_start_time)
        self.mph_end_time = min(self.global_process_end_time, self.mph_end_time)
        
        self.mph_start_time_text.setText(self.mph_start_time.strftime("%H:%M:%S"))
        self.mph_end_time_text.setText(self.mph_end_time.strftime("%H:%M:%S"))
        
        if self.mph_start_time == self.mph_end_time:
            self.mph_value.setText("MPH: 0")
            return
        
        self.wafer_tab.set_mph_start_time_marker(self.mph_start_time)
        self.pm_tab.set_mph_start_time_marker(self.mph_start_time)
        self.wafer_tab.set_mph_end_time_marker(self.mph_end_time)
        self.pm_tab.set_mph_end_time_marker(self.mph_end_time)
        
        num_of_processed_wafer = 0
        for i, (PM_id, process, start_time, end_time) in enumerate(self.pm_data):
            if start_time >= self.mph_start_time and end_time <= self.mph_end_time:
                num_of_processed_wafer += 1
                
            elif start_time < self.mph_start_time and end_time > self.mph_start_time:
                num_of_processed_wafer += (end_time - self.mph_start_time).total_seconds() / (end_time - start_time).total_seconds()
                
            elif start_time < self.mph_end_time and end_time > self.mph_end_time:
                num_of_processed_wafer += (self.mph_end_time - start_time).total_seconds() / (end_time - start_time).total_seconds()
                
            
        mph = num_of_processed_wafer / (self.mph_end_time - self.mph_start_time).total_seconds() * 3600
        
        self.mph_value.setText(f"MPH: {mph:.2f}")
        self.mph_diff_time.setText(str(self.mph_end_time - self.mph_start_time))
        
        

    def toggle_animation(self):
        if self.play_button.isChecked():
            self.play_button.setText("⏸")
            speed = min(100, float(self.speed_input.text() or "1"))
            interval = int(1000 / speed)
            self.controller.timer.start(interval)
        else:
            self.play_button.setText("▶")
            self.controller.timer.stop()
            
            
    def update_speed(self):
        try:
            speed = min(100, float(self.speed_input.text() or "1"))
            self.speed_input.setText(f"{speed}")
            interval = int(1000 / speed)
            if self.play_button.isChecked():
                self.controller.timer.setInterval(interval)
        except ValueError:
            self.speed_input.setText("1")
            self.controller.timer.setInterval(1000)

    def slider_changed(self, value):
        self.controller.current_frame = value
        self.controller.update_frame()
        self.update_frame()
        
    def jump_to_time(self, selected_time: datetime):
        if not self.controller.history:
            return

        base_time = self.controller.history[0]["date_time"]
        
        seconds_diff = (selected_time - base_time).total_seconds()
        frame_index = round(seconds_diff)

        # 유효 범위 체크
        frame_index = max(0, min(frame_index, len(self.controller.history) - 1))

        self.controller.current_frame = frame_index
        self.controller.update_frame()
        self.update_frame()
        
        
    def update_frame(self):
        if not self.controller.history: return
        self.current_time = self.controller.history[0]["date_time"] + timedelta(seconds=self.controller.current_frame)
        self.wafer_tab.set_time_marker(self.current_time)
        self.pm_tab.set_time_marker(self.current_time)
        
    


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EtcherMainWindow()
    window.show()
    sys.exit(app.exec_())
