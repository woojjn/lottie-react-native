
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsEllipseItem, QGraphicsTextItem
from PyQt5.QtGui import QBrush, QColor, QFont
from utils import WaferStatus, PMProcess, RobotAction, PROCESS_COLORS

class EtcherView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(0, 0, 1500, 900)
        self.setScene(self.scene)
        self.module_position = dict()
        self.module_rect = dict()
        self.wafer = dict()
        self.wafer_text = dict()
        self.pm_processing_time_text = dict()
        self.draw_modules()
        self.init_items()
        
    def resizeEvent(self, event):
        self.resetTransform()  # 기존 스케일 초기화
        self.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)
        self.scale(2, 2)
        super().resizeEvent(event)

    def draw_modules(self):
        font = QFont("Arial", 12, QFont.Bold)
        
        # LP (3개)
        for i in range(3):
            base_x, base_y = 150 + i * 170, 700
            text = QGraphicsTextItem(f"LP{i+1}")
            text.setPos(90 + i * 170 , 720)
            text.setFont(font)
            text.setZValue(0)
            self.scene.addItem(text)
            
            self.module_rect[f"LP{i+1}"] = (base_x - 100, base_y - 100, 125, 125)
            
            for row in range(5):
                for col in range(5):
                    x = base_x - col * 25
                    y = base_y - row * 25
                    w, h = 20, 20
                    self.module_position[f"LP{i+1}-{5 * row + col + 1}"] = (x, y)
                    self.module_rect[f"LP{i+1}-{5 * row + col + 1}"] = (x, y, w, h)
                    rect = QGraphicsRectItem(x, y, w, h)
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
                    w, h = 15, 15
                    self.module_position[f"ST{i+1}-{5 * row + col + 1}"] = (x, y)
                    self.module_rect[f"ST{i+1}-{5 * row + col + 1}"] = (x, y, w, h)
                    rect = QGraphicsRectItem(x, y, w, h)
                    rect.setBrush(QBrush(Qt.white))
                    self.scene.addItem(rect)

        # PM 챔버
        for i in range(5):
            x = 50 + i * 100
            y = 30
            w, h = 80, 80
            text = QGraphicsTextItem(f"PM{i+1}")
            text.setPos(x + 5, y-35)
            text.setFont(font)
            self.scene.addItem(text)
            
            self.module_position[f"PM{i+1}"] = (x, y)
            self.module_rect[f"PM{i+1}"] = (x, y, w, h)
            rect = QGraphicsRectItem(x, y, w, h)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
            
        # BM
        for i in range(2):
            x = 200 + i * 100
            y = 300
            w, h = 60, 60
            text = QGraphicsTextItem(f"BM{i+1}")
            text.setPos(x + 5, y+60)
            text.setFont(font)
            self.scene.addItem(text)
            self.module_position[f"BM{i+1}"] = (x, y)
            self.module_rect[f"BM{i+1}"] = (x, y, w, h)
            rect = QGraphicsRectItem(x, y, w, h)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
        
        # AL
        for i in range(1):
            x = 450
            y = 450
            w, h = 60, 60
            text = QGraphicsTextItem(f"AL")
            text.setPos(x + 10, y+60)
            text.setFont(font)
            self.scene.addItem(text)
            self.module_position[f"AL"] = (x, y)
            self.module_rect[f"AL"] = (x, y, w, h)
            rect = QGraphicsRectItem(x, y, w, h)
            rect.setBrush(QBrush(Qt.white))
            self.scene.addItem(rect)
            
            
        # VTM
        circle = QGraphicsEllipseItem(250, 150, 80, 80)
        self.module_position[f"VTM"] = (250, 150)
        self.module_rect[f"VTM"] = (250, 150, 80, 80)
        circle.setBrush(QBrush(Qt.white))
        self.scene.addItem(circle)
        text = QGraphicsTextItem(f"VTM")
        text.setPos(265, 140)
        text.setFont(font)
        self.scene.addItem(text)
        for i, arm in enumerate(["A", "B"]):
            x = 220 + 80 * i
            y = 170
            w, h = 60, 40
            self.module_position[f"VTM-{arm}"] = (x, y)
            self.module_rect[f"VTM-{arm}"] = (x, y, w, h)
            circle = QGraphicsRectItem(x, y, w, h)
            circle.setBrush(QBrush(Qt.white))
            self.scene.addItem(circle)
            
            text = QGraphicsTextItem(f"{arm}")
            text.setPos(x + 5, y + 5)
            text.setFont(font)
            self.scene.addItem(text)
        
        # ATM
        circle = QGraphicsEllipseItem(250, 450, 80, 80)
        self.module_position[f"ATM"] = (250, 450)
        self.module_rect[f"ATM"] = (250, 450, 80, 80)
        circle.setBrush(QBrush(Qt.white))
        self.scene.addItem(circle)
        text = QGraphicsTextItem(f"ATM")
        text.setPos(265, 440)
        text.setFont(font)
        self.scene.addItem(text)
        for i, arm in enumerate(["A", "B"]):
            x = 220 + 80 * i
            y = 470
            w, h = 60, 40
            self.module_position[f"ATM-{arm}"] = (x, y)
            self.module_rect[f"ATM-{arm}"] = (x, y, w, h)
            circle = QGraphicsRectItem(x, y, w, h)
            circle.setBrush(QBrush(Qt.white))
            self.scene.addItem(circle)
            
            text = QGraphicsTextItem(f"{arm}")
            text.setPos(x + 5, y + 5)
            text.setFont(font)
            self.scene.addItem(text)

    def init_items(self):
        font = QFont("Arial", 10, QFont.Bold)
        
        # Recipe
        self.recipe_text = {f"LP{i+1}":QGraphicsTextItem() for i in range(3)}
        for lp_id in self.recipe_text:
            self.recipe_text[lp_id].setFont(QFont("Arial", 7, QFont.Bold))
            self.recipe_text[lp_id].setDefaultTextColor(QColor("#000000"))
            self.scene.addItem(self.recipe_text[lp_id])

        # PM 프로세싱
        self.pm_processing_time_text = {f"PM{i+1}":QGraphicsTextItem("") for i in range(5)}
        self.pm_process_text = {f"PM{i+1}":QGraphicsTextItem("") for i in range(5)}
        self.pm_ch_status = {f"PM{i+1}":QGraphicsRectItem() for i in range(5)}
        for pm_id in self.pm_processing_time_text:
            x, y, w, h = self.module_rect[pm_id]
            
            self.pm_ch_status[pm_id].setRect(x+1, y+1, w-2, h-2)
            self.pm_ch_status[pm_id].setBrush(QColor("#ffffff"))
            self.scene.addItem(self.pm_ch_status[pm_id])
            
            
            self.pm_processing_time_text[pm_id].setPos(x , y + h)
            self.pm_processing_time_text[pm_id].setFont(font)
            self.pm_processing_time_text[pm_id].setDefaultTextColor(QColor("#00ff00"))
            self.scene.addItem(self.pm_processing_time_text[pm_id])
            
            self.pm_process_text[pm_id].setPos(x, y)
            self.pm_process_text[pm_id].setFont(font)
            self.pm_process_text[pm_id].setDefaultTextColor(QColor("#000000"))
            self.scene.addItem(self.pm_process_text[pm_id])
            
            
        # AL 프로세싱
        self.al_processing_time_text = {f"AL":QGraphicsTextItem("") for i in range(1)}
        for al_id in self.al_processing_time_text:
            x, y = self.module_position[al_id]
            self.al_processing_time_text[al_id].setPos(x , y - 30)
            self.al_processing_time_text[al_id].setFont(font)
            self.al_processing_time_text[al_id].setDefaultTextColor(QColor("#000000"))
            self.scene.addItem(self.al_processing_time_text[al_id])
        
        # ATM 프로세싱
        self.atm_processing_time_text = {f"{arm_id}":QGraphicsTextItem("") for arm_id in ["ATM-A", "ATM-B"]}
        self.atm_process_text = {f"{arm_id}":QGraphicsTextItem("") for arm_id in ["ATM-A", "ATM-B"]}
        for arm_id in self.atm_processing_time_text:
            x, y = self.module_position[arm_id]
            self.atm_processing_time_text[arm_id].setPos(x , y+60)
            self.atm_processing_time_text[arm_id].setFont(font)
            self.atm_processing_time_text[arm_id].setDefaultTextColor(QColor("#00ff00"))
            self.scene.addItem(self.atm_processing_time_text[arm_id])
            
            x, y = self.module_position[arm_id]
            self.atm_process_text[arm_id].setPos(x , y+48)
            self.atm_process_text[arm_id].setFont(QFont("Arial", 7, QFont.Bold))
            self.atm_process_text[arm_id].setDefaultTextColor(QColor("#000000"))
            self.scene.addItem(self.atm_process_text[arm_id])
            
        # VTM 프로세싱
        self.vtm_processing_time_text = {f"{arm_id}":QGraphicsTextItem("") for arm_id in ["VTM-A", "VTM-B"]}
        self.vtm_process_text = {f"{arm_id}":QGraphicsTextItem("") for arm_id in ["VTM-A", "VTM-B"]}
        for arm_id in self.vtm_processing_time_text:
            x, y = self.module_position[arm_id]
            self.vtm_processing_time_text[arm_id].setPos(x , y+60)
            self.vtm_processing_time_text[arm_id].setFont(font)
            self.vtm_processing_time_text[arm_id].setDefaultTextColor(QColor("#00ff00"))
            self.scene.addItem(self.vtm_processing_time_text[arm_id])
            
            x, y = self.module_position[arm_id]
            self.vtm_process_text[arm_id].setPos(x , y+48)
            self.vtm_process_text[arm_id].setFont(QFont("Arial", 7, QFont.Bold))
            self.vtm_process_text[arm_id].setDefaultTextColor(QColor("#000000"))
            self.scene.addItem(self.vtm_process_text[arm_id])
            
        # 웨이퍼 초기화
        self.wafer = {f"LP{LP_id}-{wafer_id}":QGraphicsEllipseItem(0, 0, 60, 60) for LP_id in [1, 2, 3] for wafer_id in range(1, 26)}
        self.wafer_text = {wafer_key:QGraphicsTextItem(wafer_key.replace("LP1-", "A ").replace("LP2-", "B ").replace("LP3-", "C ")) for wafer_key in self.wafer}
        for wafer_id, wafer_value in self.wafer.items():
            self.wafer[wafer_id].setBrush(Qt.red)
            self.wafer[wafer_id].setVisible(False)
            self.scene.addItem(self.wafer[wafer_id])
            
            self.wafer_text[wafer_id].setVisible(False)
            self.scene.addItem(self.wafer_text[wafer_id])
            
    def update_recipe(self, recipe_log):
        for lp_id, recipe in recipe_log.items():
            x, y, w, h = self.module_rect[lp_id]
            self.recipe_text[lp_id].setPlainText(recipe)
            text_rect = self.recipe_text[lp_id].boundingRect()
            text_w, text_h = text_rect.width(), text_rect.height()
            text_x = x + (w - text_w) // 2
            text_y = y - 20
            self.recipe_text[lp_id].setPos(text_x, text_y)
            self.recipe_text[lp_id].setZValue(100)

    def update_wafer(self, wafer_log):
        COLOR_WAFER_NORMAL = "#118dee"
        COLOR_WAFER_PROCESSING = "#00ffc3"
        COLOR_WAFER_COMPLETED = "#ee6d10" 
        
        for wafer_id, wafer in wafer_log.items():
            wafer_number = int(wafer_id.split("-")[1])
            if wafer is None:
                self.wafer[wafer_id].setVisible(False)
                self.wafer_text[wafer_id].setVisible(False)
            else:
                self.wafer[wafer_id].setVisible(True)
                self.wafer_text[wafer_id].setVisible(True)
                
                position, status = wafer
                
                wafer_w, wafer_h = 60, 60
                                
                if "LP" in position:
                    pos = wafer_id
                    wafer_w, wafer_h = 20, 20
                elif "ST" in position:
                    pos = f"{position}-{wafer_number}"
                    wafer_w, wafer_h = 15, 15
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
                    self.wafer_text[wafer_id].setVisible(False)
                
                module_x, module_y, module_w, module_h = self.module_rect[pos]
                wafer_x = module_x + (module_w - wafer_w) // 2
                wafer_y = module_y + (module_h - wafer_h) // 2
                self.wafer[wafer_id].setRect(wafer_x, wafer_y, wafer_w, wafer_h)
                
                
                font = QFont("Arial", wafer_w//4, QFont.Bold)
                self.wafer_text[wafer_id].setFont(font)
                wafer_text_rect = self.wafer_text[wafer_id].boundingRect()
                _, _, text_w, text_h = wafer_text_rect.x(), wafer_text_rect.y(), wafer_text_rect.width(), wafer_text_rect.height()
                text_x = wafer_x + (wafer_w - text_w) // 2
                text_y = wafer_y + (wafer_h - text_h) // 2
                self.wafer_text[wafer_id].setPos(text_x, text_y)
                

    def update_pm_status(self, pm_log):
        for pm_id, pm in pm_log.items():
            pm_status, processing_time, end_time = pm
            if pm_status == PMProcess.PreEnd or pm_status == PMProcess.MainEnd or pm_status == PMProcess.PostEnd:
                end_time = "-"
            self.pm_processing_time_text[pm_id].setPlainText(f"{processing_time}/{end_time}")
            color = PROCESS_COLORS.get(pm_status, "#ffffff")
            
            if pm_status == PMProcess.Pre:
                self.pm_process_text[pm_id].setPlainText("Pre...")
            elif pm_status == PMProcess.PreEnd:
                self.pm_process_text[pm_id].setPlainText("Idle")
            elif pm_status == PMProcess.Main:
                self.pm_process_text[pm_id].setPlainText("")
            elif pm_status == PMProcess.MainEnd:
                self.pm_process_text[pm_id].setPlainText("")
            elif pm_status == PMProcess.Post:
                self.pm_process_text[pm_id].setPlainText("Post...")
            elif pm_status == PMProcess.PostEnd:
                self.pm_process_text[pm_id].setPlainText("Standby")
            else:
                self.pm_process_text[pm_id].setPlainText("Standby")
            
            self.pm_processing_time_text[pm_id].setDefaultTextColor(QColor("#000000"))
            self.pm_ch_status[pm_id].setBrush(QColor(color))
            # if end_time == 0:
                # self.pm_processing_time_text[pm_id].setDefaultTextColor(QColor("#00ff00"))
            # if processing_time < end_time:
            #     self.pm_processing_time_text[pm_id].setDefaultTextColor(QColor("#000000"))
            # else:
            #     self.pm_processing_time_text[pm_id].setDefaultTextColor(QColor("#ff0000"))
                
                
                
    def update_al_status(self, al_log):
        for al_id, al in al_log.items():
            al_status, processing_time, end_time = al
            self.al_processing_time_text[al_id].setPlainText(f"{processing_time}/{end_time}")
            
            if end_time == 0:
                self.al_processing_time_text[al_id].setDefaultTextColor(QColor("#000000"))
            elif processing_time < end_time:
                self.al_processing_time_text[al_id].setDefaultTextColor(QColor("#000000"))
            else:
                self.al_processing_time_text[al_id].setDefaultTextColor(QColor("#ff0000"))
                
    def update_atm_status(self, atm_log):
        for arm_id, atm in atm_log.items():
            arm_status, position, processing_time, end_time = atm
            
            if arm_status == RobotAction.Pick:
                process_text = f"[Pick]{position}"
                process_color = "#ff0000"
            elif arm_status == RobotAction.Place:
                process_text = f"[Place]{position}"
                process_color = "#0000ff"
            elif arm_status == RobotAction.Move:
                process_text = f"[Move]{position}"
                process_color = "#aaaaaa"
            elif arm_status == RobotAction.Wait:
                process_text = f"[Wait]"
                process_color = "#000000"
                
            self.atm_process_text[arm_id].setPlainText(process_text)
            self.atm_process_text[arm_id].setDefaultTextColor(QColor(process_color))
            
            self.atm_processing_time_text[arm_id].setPlainText(f"{processing_time}/{end_time}")
            
            if end_time == 0:
                self.atm_processing_time_text[arm_id].setDefaultTextColor(QColor("#ff0000"))
            elif processing_time < end_time:
                self.atm_processing_time_text[arm_id].setDefaultTextColor(QColor("#000000"))
            else:
                self.atm_processing_time_text[arm_id].setDefaultTextColor(QColor("#ff0000"))
                
    def update_vtm_status(self, vtm_log):
        for arm_id, vtm in vtm_log.items():
            arm_status, position, processing_time, end_time = vtm
            
            if arm_status == RobotAction.Pick:
                process_text = f"[Pick]{position}"
                process_color = "#ff0000"
            elif arm_status == RobotAction.Place:
                process_text = f"[Place]{position}"
                process_color = "#0000ff"
            elif arm_status == RobotAction.Move:
                process_text = f"[Move]{position}"
                process_color = "#aaaaaa"
            elif arm_status == RobotAction.Wait:
                process_text = f"[Wait]"
                process_color = "#000000"
                
            self.vtm_process_text[arm_id].setPlainText(process_text)
            self.vtm_process_text[arm_id].setDefaultTextColor(QColor(process_color))
            
            self.vtm_processing_time_text[arm_id].setPlainText(f"{processing_time}/{end_time}")
            
            if end_time == 0:
                self.vtm_processing_time_text[arm_id].setDefaultTextColor(QColor("#ff0000"))
            elif processing_time < end_time:
                self.vtm_processing_time_text[arm_id].setDefaultTextColor(QColor("#000000"))
            else:
                self.vtm_processing_time_text[arm_id].setDefaultTextColor(QColor("#ff0000"))