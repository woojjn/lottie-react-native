
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsEllipseItem, QGraphicsTextItem
from PyQt5.QtGui import QBrush, QColor, QFont
from utils import WaferStatus, PMProcess

class EtcherView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(0, 0, 1500, 900)
        self.setScene(self.scene)
        self.module_position = dict()
        self.wafer = dict()
        self.wafer_text = dict()
        self.pm_text = dict()
        self.draw_modules()
        self.init_items()

    def draw_modules(self):
        font = QFont("Arial", 12, QFont.Bold)
        
        # LP (3개)
        for i in range(3):
            text = QGraphicsTextItem(f"LP{i+1}")
            text.setPos(90 + i * 170 , 720)
            text.setFont(font)
            text.setZValue(0)
            self.scene.addItem(text)
            for row in range(5):
                for col in range(5):
                    x = 150 + i * 170 - col * 25
                    y = 700 - row * 25
                    self.module_position[f"LP{i+1}-{5 * row + col + 1}"] = (x, y)
                    rect = QGraphicsRectItem(x, y, 20, 20)
                    rect.setBrush(QBrush(Qt.white))
                    rect.setZValue(0)
                    self.scene.addItem(rect)

        # ST (2개)
        for i in range(2):
            text = QGraphicsTextItem(f"ST{i+1}")
            text.setPos(-10, 330 + i * 150)
            text.setFont(font)
            self.scene.addItem(text)
            for row in range(5):
                for col in range(5):
                    x = 130 - col * 20
                    y = 380 + i * 150 - row * 20
                    self.module_position[f"ST{i+1}-{5 * row + col + 1}"] = (x, y)
                    rect = QGraphicsRectItem(x, y, 15, 15)
                    rect.setBrush(QBrush(Qt.white))
                    self.scene.addItem(rect)

        # PM 챔버
        for i in range(5):
            x = 50 + i * 100
            y = 50
            text = QGraphicsTextItem(f"PM{i+1}")
            text.setPos(x + 5, y-35)
            text.setFont(font)
            self.scene.addItem(text)
            
            self.module_position[f"PM{i+1}"] = (x, y)
            rect = QGraphicsRectItem(x, y, 60, 60)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
            
        # BM
        for i in range(2):
            x = 200 + i * 100
            y = 250
            text = QGraphicsTextItem(f"BM{i+1}")
            text.setPos(x + 5, y+60)
            text.setFont(font)
            self.scene.addItem(text)
            self.module_position[f"BM{i+1}"] = (x, y)
            rect = QGraphicsRectItem(x, y, 60, 60)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
        
        # AL
        for i in range(1):
            x = 450
            y = 450
            text = QGraphicsTextItem(f"AL")
            text.setPos(x + 10, y+60)
            text.setFont(font)
            self.scene.addItem(text)
            self.module_position[f"AL"] = (x, y)
            rect = QGraphicsRectItem(x, y, 60, 60)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
            
            
        # VTM
        circle = QGraphicsEllipseItem(250, 150, 80, 80)
        circle.setBrush(QBrush(Qt.white))
        self.scene.addItem(circle)
        text = QGraphicsTextItem(f"VTM")
        text.setPos(265, 210)
        text.setFont(font)
        self.scene.addItem(text)
        for i, arm in enumerate(["A", "B"]):
            x = 220 + 80 * i
            y = 170
            self.module_position[f"VTM-{arm}"] = (x, y-10)
            circle = QGraphicsRectItem(x, y, 60, 40)
            circle.setBrush(QBrush(Qt.white))
            self.scene.addItem(circle)
            
            text = QGraphicsTextItem(f"{arm}")
            text.setPos(x + 5, y + 5)
            text.setFont(font)
            self.scene.addItem(text)
        
        # ATM
        circle = QGraphicsEllipseItem(250, 450, 80, 80)
        circle.setBrush(QBrush(Qt.white))
        self.scene.addItem(circle)
        text = QGraphicsTextItem(f"ATM")
        text.setPos(265, 510)
        text.setFont(font)
        self.scene.addItem(text)
        for i, arm in enumerate(["A", "B"]):
            x = 220 + 80 * i
            y = 470
            self.module_position[f"ATM-{arm}"] = (x, y-10)
            circle = QGraphicsRectItem(x, y, 60, 40)
            circle.setBrush(QBrush(Qt.white))
            self.scene.addItem(circle)
            
            text = QGraphicsTextItem(f"{arm}")
            text.setPos(x + 5, y + 5)
            text.setFont(font)
            self.scene.addItem(text)

    def init_items(self):
        font = QFont("Arial", 10)
        font.setBold(True)
        
        
        # PM 프로세싱
        self.pm_text = {f"PM{i+1}":QGraphicsTextItem("0/0") for i in range(5)}
        for pm_key in self.pm_text:
            x, y = self.module_position[pm_key]
            
            self.pm_text[pm_key].setPos(x , y + 60)
            self.pm_text[pm_key].setFont(font)
            self.pm_text[pm_key].setDefaultTextColor(QColor("#00ff00"))
            self.scene.addItem(self.pm_text[pm_key])
            
        # 웨이퍼 초기화
        self.wafer = {f"LP{LP_id}-{wafer_id}":QGraphicsEllipseItem(0, 0, 60, 60) for LP_id in [1, 2, 3] for wafer_id in range(1, 26)}
        self.wafer_text = {wafer_key:QGraphicsTextItem(wafer_key.replace("LP1-", "A ").replace("LP2-", "B ").replace("LP3-", "C ")) for wafer_key in self.wafer}
        for wafer_key, wafer_value in self.wafer.items():
            self.wafer[wafer_key].setBrush(Qt.red)
            self.wafer[wafer_key].setVisible(False)
            self.scene.addItem(self.wafer[wafer_key])
            
            self.wafer_text[wafer_key].setVisible(False)
            self.scene.addItem(self.wafer_text[wafer_key])
            

    def update_wafer(self, wafer_log):
        COLOR_WAFER_NORMAL = "#118dee"
        COLOR_WAFER_PROCESSING = "#00ffc3"
        COLOR_WAFER_COMPLETED = "#ee6d10" 
        
        for wafer_id, wafer in wafer_log.items():
            wafer_number = int(wafer_id.split("-")[1])
            if wafer is None:
                self.wafer[wafer_id].setVisible(False)
            else:
                self.wafer[wafer_id].setVisible(True)
                self.wafer_text[wafer_id].setVisible(True)
                
                position, status = wafer
                
                w, h = 60, 60
                                
                if "LP" in position:
                    pos = wafer_id
                    w, h = 20, 20
                elif "ST" in position:
                    pos = f"{position}-{wafer_number}"
                    w, h = 15, 15
                else:
                    pos = position
                  
                if status == WaferStatus.Unprocessed:
                    self.wafer[wafer_id].setBrush(QColor(COLOR_WAFER_NORMAL))  
                elif status == WaferStatus.Processing:
                    self.wafer[wafer_id].setBrush(QColor(COLOR_WAFER_PROCESSING))
                elif status == WaferStatus.Processed:
                    self.wafer[wafer_id].setBrush(QColor(COLOR_WAFER_COMPLETED))
                elif status == WaferStatus.Empty:
                    self.wafer[wafer_id].setVisible(False)
                
                x, y = self.module_position[pos]
                self.wafer[wafer_id].setRect(x, y, w, h)
                
                font = QFont("Arial", w//4, QFont.Bold)
                
                self.wafer_text[wafer_id].setFont(font)
                self.wafer_text[wafer_id].setPos(x, y)

    def update_pm_status(self, pm_log):
        for pm_id, pm in pm_log.items():
            pm_status, processing_time, end_time = pm
            self.pm_text[pm_id].setPlainText(f"{processing_time}/{end_time}")
            if end_time == 0:
                self.pm_text[pm_id].setDefaultTextColor(QColor("#00ff00"))
            elif processing_time <= end_time:
                self.pm_text[pm_id].setDefaultTextColor(QColor("#000000"))
            else:
                self.pm_text[pm_id].setDefaultTextColor(QColor("#ff0000"))