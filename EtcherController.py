from PyQt5.QtCore import QTimer
from datetime import timedelta

class EtcherController:
    def __init__(self, view, slider, time_label, speed_input, play_button):
        self.view = view
        self.slider = slider
        self.time_label = time_label
        self.speed_input = speed_input
        self.play_button = play_button

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        self.history = []
        self.current_frame = 0

    def load_history(self, history):
        self.history = history
        self.slider.setMaximum(len(history) - 1)
        self.current_frame = 0
        self.update_frame()

    def update_frame(self):
        if not self.history:
            return
        frame = self.current_frame
        data = self.history[frame]
        self.view.update_recipe(data["recipe"])
        self.view.update_wafer(data["wafer"])
        self.view.update_pm_status(data["pm"])
        self.view.update_al_status(data["al"])
        self.view.update_atm_status(data["atm"])
        self.view.update_vtm_status(data["vtm"])
        frame_time = (self.history[0]["date_time"] + timedelta(seconds=frame))
        self.time_label.setText(frame_time.strftime("%H:%M:%S"))
        self.slider.blockSignals(True)
        self.slider.setValue(frame)
        self.slider.blockSignals(False)
        self.current_frame += 1
        if self.current_frame >= len(self.history):
            self.timer.stop()
            self.play_button.setChecked(False)
            self.play_button.setText("▶")
            
                    
