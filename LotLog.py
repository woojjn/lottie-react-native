import re
from datetime import datetime
from enum import Enum, auto
from collections import OrderedDict
from EtcherSystem import PMProcess


class Task(Enum):
    RecipeStart=0
    RecipeEnd=auto()
    PickStart=auto()
    PickSuccess=auto()
    PlaceStart=auto()
    PlaceSuccess=auto()
    AlignStart=auto()
    AlignSuccess=auto()
    ProcessStart=auto()
    ProcessEnd=auto()


class LotLog:
    # 로그 패턴 정규식 정의
    LOG_PATTERNS = {
        "Log Start": re.compile(r"Run Recipe (\w+) Read Start.*"),
        "Log End": re.compile(r"Scheduler System Complete.*"),
        "ATM Pick Place": re.compile(r"FM Handling (\w+) (\w+) (to|from) (\w+)\(([AB]),.*?\).*"),
        "VTM Pick Place": re.compile(r"TM1 Handling (\w+) (\w+) (to|from) (\w+)\(.*?\)\[F([AB])?\].*"),
        "Align": re.compile(r"FM Handling (Running|Success) at (AL).*"),
        # "GotoBM": re.compile(r"(\w+) Handling (\w+) Goto (\w+?\(.*?\)).*"),
        "Process": re.compile(r"PM (Pre Process|Post Process|Process) (Start|End) at (PM\d+).*"),
    }
    
    def __init__(self):
        self.raw_log = OrderedDict()
        self.SYSTEM_log = OrderedDict()
        self.TM_log = OrderedDict()
        self.PM_log = OrderedDict()
        
    def parse_log_line(self, line):
        if len(line.split(maxsplit=3)) < 4:
            return False
        
        date, time, LP_id, message = line.split(maxsplit=3)
        date_time = datetime.strptime(date + time, "%Y/%m/%d%H:%M:%S")
        LP_id = LP_id.replace("LOT", "LP")
        
        wafer = message.rsplit()[-1]
        if wafer.isdigit(): wafer = int(wafer)
        else: wafer = None
        
        return date_time, LP_id, wafer, message

        
    def load(self, lot_log_path):
        with open(lot_log_path, "r") as f:
            lines = f.readlines()

        for line in lines:
            date_time, LP_id, wafer_id, message = self.parse_log_line(line)
            
            for pattern_name, pattern in self.LOG_PATTERNS.items():
                matched = re.match(pattern, message)
                
                if not matched: continue

                if pattern_name == "Log Start":
                    if date_time not in self.SYSTEM_log:
                        self.SYSTEM_log[date_time] = []
                    recipe_name = matched.group(1)
                    self.SYSTEM_log[date_time].append({"LP":LP_id, "task":Task.RecipeStart, "recipe":recipe_name})
                    
                elif pattern_name == "Log End":
                    if date_time not in self.SYSTEM_log:
                        self.SYSTEM_log[date_time] = []
                    self.SYSTEM_log[date_time].append({"LP":LP_id, "task":Task.RecipeEnd})
                    
                elif pattern_name == "ATM Pick Place":
                    if date_time not in self.TM_log:
                        self.TM_log[date_time] = []
                        
                    action, status, position, arm_id = matched.group(1, 2, 4, 5)
                    TM_id = "ATM"
                    
                    if action == "Pick":
                        if status == "Start": task = Task.PickStart
                        elif status == "Success": task = Task.PickSuccess
                    elif action == "Place":
                        if status == "Start": task = Task.PlaceStart
                        elif status == "Success": task = Task.PlaceSuccess
                        
                    self.TM_log[date_time].append({"LP":LP_id, "Wafer": wafer_id, "task":task, "position":position, "TM":f"{TM_id}-{arm_id}"})
                    
                    
                elif pattern_name == "VTM Pick Place":
                    if date_time not in self.TM_log:
                        self.TM_log[date_time] = []
                        
                    action, status, position, arm_id = matched.group(1, 2, 4, 5)
                    TM_id = "VTM"
                    
                    if action == "Pick":
                        if status == "Start": task = Task.PickStart
                        elif status == "Success": task = Task.PickSuccess
                    elif action == "Place":
                        if status == "Start": task = Task.PlaceStart
                        elif status == "Success": task = Task.PlaceSuccess
                        
                    self.TM_log[date_time].append({"LP":LP_id, "Wafer": wafer_id, "task":task, "position":position, "TM":f"{TM_id}-{arm_id}"})
                    
                    
                elif pattern_name == "Align":
                    if date_time not in self.TM_log:
                        self.TM_log[date_time] = []
                        
                    status, position = matched.group(1, 2)
                    
                    if status == "Running":
                        self.TM_log[date_time].append({"LP":LP_id, "Wafer": wafer_id, "task":Task.AlignStart, "position":position})
                    elif status == "Success":
                        self.TM_log[date_time].append({"LP":LP_id, "Wafer": wafer_id, "task":Task.AlignStart, "position":position})
                        
                elif pattern_name == "Process":
                    if date_time not in self.PM_log:
                        self.PM_log[date_time] = []
                        
                    process, status, PM_id = matched.group(1, 2, 3)
                    
                    if process == "Pre Process":
                        pm_process = PMProcess.Pre
                    elif process == "Post Process":
                        pm_process = PMProcess.Post
                    elif process == "Process":
                        pm_process = PMProcess.Main
                        
                    if status == "Start":
                        task = Task.ProcessStart
                    elif status == "End":
                        task = Task.ProcessEnd
                        
                    self.PM_log[date_time].append({"LP":LP_id, "task":task, "process":pm_process, "position":position})
                        
                        
        self.SYSTEM_log = OrderedDict(sorted(self.SYSTEM_log.items(), key=lambda x:x[0]))
        self.TM_log = OrderedDict(sorted(self.TM_log.items(), key=lambda x:x[0]))
        self.PM_log = OrderedDict(sorted(self.PM_log.items(), key=lambda x:x[0]))
        
        
        