import re
from datetime import datetime
from collections import OrderedDict
from utils import Task, PMProcess



class LotLog(OrderedDict):
    # 로그 패턴 정규식 정의
    LOG_PATTERNS = {
        "Log Start": re.compile(r"Run Recipe (.+) Read Start.*"),
        "Log End": re.compile(r"Scheduler System.*"),
        "Mapping": re.compile(r"Wait for Scheduling.*SCHWAIT.*([2BC]{25}).*"),
        "ATM Pick Place": re.compile(r"FM Handling (Pick|Place) (Start|Success) (to|from) (\w+\((.+),(.+)?\)).*"),
        "VTM Pick Place": re.compile(r"TM1 Handling (Pick|Place) (Start|Success) (to|from) (\w+)\((\d+):.*?\)\[F([AB]).*?\].*"),
        "Align": re.compile(r"FM Handling (Running|Success) at (AL).*"),
        # "GotoBM": re.compile(r"(\w+) Handling (\w+) Goto (\w+?\(.*?\)).*"),
        "Process": re.compile(r"PM (Pre Process|Post Process|Process) (Start|End) at (PM\d+).*"),
    }
    
    def __init__(self):
        # self.raw_log = OrderedDict()
        # self = OrderedDict()
        # self.SYSTEM_log = OrderedDict()
        # self.TM_log = OrderedDict()
        # self.PM_log = OrderedDict()
        pass
    
    def _convert_position(self, position):
        if "IC" in position:
            number_str = position.split(":")[-1].split(",")[0].strip()
            number = int(number_str)
            if 0 < number <= 25:
                return "ST1"
            elif number <= 50:
                return "ST2"
            else:
                return "ST" # ST2 범위를 벗어난 경우
        else:
            return position[:position.find("(")].replace("CM", "LP")
        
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
            
        f = open(lot_log_path.replace("lotdata.log", "matching_log.log"), "w")
            
        print(f"{lot_log_path}({len(lines)})")

        for line in lines:
            date_time, LP_id, wafer_id, message = self.parse_log_line(line)
            
            for pattern_name, pattern in self.LOG_PATTERNS.items():
                matched = re.match(pattern, message)
                
                if not matched: continue
                
                f.write(line)
                
                if date_time not in self:
                    self[date_time] = []
                    
                if pattern_name == "Log Start":
                    recipe_name = matched.group(1)
                    data = {"LP":LP_id, "task":Task.RecipeStart, "recipe":recipe_name}
                    
                elif pattern_name == "Log End":
                    data = {"LP":LP_id, "task":Task.RecipeEnd}
                    
                elif pattern_name == "Mapping":
                    mapped_lot = matched.group(1)
                    data = {"LP":LP_id, "task":Task.Mapping, "slot_list":[i + 1 for i, v in enumerate(mapped_lot) if v == "2"]}
                    
                elif pattern_name == "ATM Pick Place":
                    action, status, position, info1, info2 = matched.group(1, 2, 4, 5, 6)
                    TM_id = "ATM"
                    
                    pos = self._convert_position(position)
                    
                    if action == "Pick":
                        if status == "Start": task = Task.PickStart
                        elif status == "Success": task = Task.PickSuccess
                        
                        BM_multi_move = re.match(r"(BM\d)\(\d+:(\d+),\d+:(\d+)\)", position)
                        if BM_multi_move:
                            wafer1_id, wafer2_id = BM_multi_move.group(2, 3)
                            self[date_time].append({"LP":LP_id, "Wafer": wafer1_id, "task":task, "position":pos, "TM":f"{TM_id}", "ARM":f"A"})
                            self[date_time].append({"LP":LP_id, "Wafer": wafer2_id, "task":task, "position":pos, "TM":f"{TM_id}", "ARM":f"B"})
                            continue
                        
                    elif action == "Place":
                        if status == "Start": task = Task.PlaceStart
                        elif status == "Success": task = Task.PlaceSuccess
                        if "LP" in pos and info1.isdigit() and info2.isdigit():
                            wafer1_id = int(info1)
                            wafer2_id = int(info2)
                            self[date_time].append({"LP":LP_id, "Wafer": wafer1_id, "task":task, "position":pos, "TM":f"{TM_id}", "ARM":f"A"})
                            self[date_time].append({"LP":LP_id, "Wafer": wafer2_id, "task":task, "position":pos, "TM":f"{TM_id}", "ARM":f"B"})
                            continue

                    else:
                        continue
                    data = {"LP":LP_id, "Wafer": wafer_id, "task":task, "position":pos, "TM":f"{TM_id}", "ARM":f"{info1.split(":")[0]}"}
                    
                    
                elif pattern_name == "VTM Pick Place":
                    action, status, position, slot_id ,arm_id = matched.group(1, 2, 4, 5, 6)
                    TM_id = "VTM"
                    
                    position = position.replace("CM", "LP")
                    
                    if action == "Pick":
                        if status == "Start": task = Task.PickStart
                        elif status == "Success": task = Task.PickSuccess
                    elif action == "Place":
                        if status == "Start": task = Task.PlaceStart
                        elif status == "Success": task = Task.PlaceSuccess
                    else:
                        continue
                        
                    data = {"LP":LP_id, "Wafer": wafer_id, "task":task, "position":position, "TM":f"{TM_id}", "ARM":f"{arm_id}"}
                    
                    
                elif pattern_name == "Align":
                    status, position = matched.group(1, 2)
                    
                    if status == "Running":
                        data = {"LP":LP_id, "Wafer": wafer_id, "task":Task.AlignStart, "position":position}
                    elif status == "Success":
                        data = {"LP":LP_id, "Wafer": wafer_id, "task":Task.AlignSuccess, "position":position}
                        
                elif pattern_name == "Process":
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
                        
                    data = {"LP":LP_id, "task":task, "process":pm_process, "position":PM_id}
                    
                    if process == "Process":
                        data["Wafer"] = wafer_id
                    
                if data not in self[date_time]:
                    self[date_time].append(data)
        
        time_sorted = OrderedDict(sorted(self.items(), key=lambda x:x[0]))
        self.clear()
        self.update(time_sorted)
        
        f.close()
        