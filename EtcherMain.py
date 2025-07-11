import sys
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QListWidget, QHBoxLayout, QFileDialog, QMessageBox, QSlider, QLabel, QLineEdit, QDialog, QSizePolicy
from glob import glob

from EtcherView import EtcherView
from EtcherController import EtcherController
from EtcherSystem import EtcherSystem  # 기존 코드에서 사용한 분석 클래스
from GraphView import MatplotlibWidget


class EtcherMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("반도체 에칭 장비 애니메이션")
        self.resize(1920, 1200)

        # View
        self.view = EtcherView()
        self.view.setSceneRect(0, 0, 600, 800)
        

        # Graph
        self.graph = MatplotlibWidget()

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
        main_layout.addWidget(self.view)
        main_layout.addWidget(self.graph)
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
            self.view, self.slider, self.time_label, self.speed_input, self.play_button
        )
        self.slider.valueChanged.connect(self.slider_changed)

        # Data
        self.vm_etcher = EtcherSystem()

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "폴더 선택", "")
        if not glob(f"{folder}/**/lotdata.log", recursive=True):
            QMessageBox.information(self, "알림", "폴더 내에 lotdata.log가 존재하지 않습니다.")
            self.update_buttons()
            return

        if folder:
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
        self.controller.load_history(self.vm_etcher.lot_log)
        self.play_button.setEnabled(True)
        
        self.graph.plot_gantt(history)
        
        
        loading_dialog.close()
        QMessageBox.information(self, "Load", f"Log load 완료!\n {'\n'.join(lotdata_paths)}")
        return True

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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EtcherMainWindow()
    window.show()
    sys.exit(app.exec_())
