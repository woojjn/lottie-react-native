from enum import Enum, auto
from datetime import datetime, timedelta
import re
from LotLog import LotLog, Task
from utils import WaferStatus, PMProcess, RobotAction

class Wafer:
    def __init__(self, LP_id="", wafer_id=0, status=WaferStatus.Unprocessed):
        self.LP_ID = LP_id
        self.WAFER_ID = wafer_id
        self.history = []
        self.status = status
        self.position = self.LP_ID
        
    def __repr__(self):
        return f"({self.LP_ID}-{self.WAFER_ID}, {self.status}, {self.position})"
    
    def set_state(self, date_time:datetime, position, state=None):
        self.position = position
        if state != None:
            self.status = state
            
        self.history.append({
            "time":date_time,
            "position":position,
            "status":self.status
            })
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["time"] <= date_time:
                return record["position"], record["status"]
        return None
    


class Module:
    def __init__(self, id, slot_list=[0]):
        self.ID = id
        self.CAPACITY = len(slot_list)
        self.slot_list = slot_list
        self.slots = {name:None for name in slot_list}
        
    def add_wafer(self, date_time:datetime, wafer:Wafer, slot_name=None):
        free_slot_list = self.get_free_slot_list()
        
        # 자동 슬롯 배정(가능한 슬롯에서 가장 끝)
        if slot_name not in free_slot_list and free_slot_list:
            slot_name = free_slot_list[-1]
            
        if self.slots[slot_name] is None:
            self.slots[slot_name] = wafer
            return True
        else:
            print(f"Slot {slot_name} in {self.__class__.__name__} is already occupied.")
            return False
            
    def remove_wafer(self, date_time:datetime, slot_name=None):
        occupied_slot_list = self.get_occupied_slot_list()
        
        # 자동 슬롯 배정(가능한 슬롯에서 가장 끝)
        if slot_name not in occupied_slot_list and occupied_slot_list:
            slot_name = occupied_slot_list[-1]
            
        if self.slots[slot_name] is not None:
            wafer = self.slots[slot_name]
            self.slots[slot_name] = None
            return wafer
        
        print(f"Slot {slot_name} in {self.ID} is empty or invalid.")
        return None
        
    def get_occupied_count(self):
        return sum(1 for slot_name, wafer in self.slots.items() if wafer is not None)
    
    def get_free_count(self):
        return sum(1 for slot_name, wafer in self.slots.items() if wafer is None)
    
    def get_free_slot_list(self):
        return [slot_name for slot_name, slot in self.slots.items() if slot is None]
    
    def get_occupied_slot_list(self):
        return [slot_name for slot_name, slot in self.slots.items() if slot is not None]



class AL(Module):
    def __init__(self, AL_id):
        super().__init__(AL_id)
        self.history = []
        
    def process_start(self, date_time:datetime):
        self.history.append({"start_time":date_time})
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        # if wafer != None:
            # wafer.set_state(date_time, self.ID)
            
        return True
        
    def process_end(self, date_time:datetime):
        if not self.history or "start_time" not in self.history[-1]:
            print(f"AL({self.ID}) has not started aligning yet.")
            return False
        self.history[-1]["end_time"] = date_time
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        # if wafer != None:
            # wafer.set_state(date_time, self.ID)
        
        return True
    
    def remove_wafer(self, date_time:datetime, slot_name=None):
        wafer = super().remove_wafer(date_time, slot_name)
        if not self.history or "start_time" not in self.history[-1]:
            print(f"AL({self.ID}) has not started aligning yet.")
            return False
        self.history[-1]["pickup_time"] = date_time
        
        return wafer
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["start_time"] <= date_time:
                pickup_time = record.get("pickup_time", False)
                end_time = record.get("end_time", pickup_time)
                if date_time <= end_time:
                    return "Aligning", (date_time - record["start_time"]).seconds, (end_time - record["start_time"]).seconds
                
                elif pickup_time and date_time < pickup_time:
                    return "Aligned", (date_time - record["start_time"]).seconds, (end_time - record["start_time"]).seconds
                
                else:
                    return "Idle", 0, 0
                
        return "Idle", 0, 0
    
    
    
class PM(Module):
    def __init__(self, PM_id):
        super().__init__(PM_id)
        self.history = []
        
    def process_start(self, date_time:datetime, process:PMProcess):
        if self.history and "end_time" not in self.history[-1]:
            self.history[-1]["end_time"] = date_time
            
            
        self.history.append({
                "process":process,
                "start_time":date_time,
            }
        )
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        if wafer != None:
            wafer.set_state(date_time, self.ID, WaferStatus.Processing)
            self.history[-1]["wafer"] = wafer.WAFER_ID
            
        return True
        
    def process_end(self, date_time:datetime, process:PMProcess):
        if not self.history or "start_time" not in self.history[-1]:
            print(f"PM({self.ID}) has not started processing yet.")
            return False
        self.history[-1]["end_time"] = date_time
        
        self.history.append({
                "process":PMProcess(process.value+1),
                "start_time":date_time,
            }
        )
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        if wafer != None:
            wafer.set_state(date_time, self.ID, WaferStatus.Processed)
            self.history[-1]["wafer"] = wafer.WAFER_ID
        
        return True
    
    def remove_wafer(self, date_time:datetime, slot_name=None):
        wafer = super().remove_wafer(date_time, slot_name)
        if not self.history or "start_time" not in self.history[-1]:
            print(f"PM({self.ID}) has not started processing yet.")
            return False
        self.history[-1]["end_time"] = date_time
        
        return wafer
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if "end_time" not in record: continue
            if record["start_time"] <= date_time:
                if date_time < record.get("pickup_time", record["end_time"]):
                    return record["process"], (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                
                # pickup_time = record.get("pickup_time", False)
                # if date_time < record["end_time"]:
                #     return record["process"], (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                # elif pickup_time and date_time < pickup_time:
                #     return PMProcess.MainEnd, (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                # else:
                #     if record["process"] == PMProcess.Pre:
                #         return PMProcess.PreEnd, (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                #     elif record["process"] == PMProcess.Main:
                #         return PMProcess.MainEnd, (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                #     elif record["process"] == PMProcess.Post:
                #         return PMProcess.PostEnd, (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
            
        return PMProcess.Standby, 0, 0

    

class Arm(Module):
    def __init__(self, arm_id):
        super().__init__(arm_id)
        self.history = []
        
    def pick_start(self, date_time:datetime, source_module:Module, slot_name):
        position_str = f"{source_module.ID}" if source_module.CAPACITY == 1 else f"{source_module.ID}-{slot_name}"
        self.history.append({"start_time":date_time, "action":RobotAction.Pick, "position":position_str})
        
        return True
        
    def pick_success(self, date_time:datetime, source_module:Module, slot_name):
        if not self.get_free_count():
            print(f"{self.ID} has already Wafer.({self.slots})")
            return False
        
        occupied_slot_list = source_module.get_occupied_slot_list()
        if not occupied_slot_list:
            print(f"{source_module.ID} doesn't have a wafer in slot.")
            return False
        
        if slot_name not in occupied_slot_list:
            slot_name = occupied_slot_list[-1]
        
        if slot_name in occupied_slot_list:
            wafer = source_module.remove_wafer(date_time, slot_name)
            success = self.add_wafer(date_time, wafer)
            
            last_index = -1
            for index in range(len(self.history)-1, -1, -1):
                if self.history[index]["action"] == RobotAction.Pick:
                    last_index = index
                    break
                
            self.history[last_index]["end_time"] = date_time
            
            if isinstance(wafer, Wafer)  and success:
                wafer.set_state(date_time, self.ID)
                return True
            
        print(f"{source_module.ID} doesn't have a {slot_name} in (occupied: {occupied_slot_list} / Total: {source_module.slot_list})")
        
        return False
    
    
    def place_start(self, date_time:datetime, target_module:Module, slot_name):
        position_str = f"{target_module.ID}" if target_module.CAPACITY == 1 else f"{target_module.ID}-{slot_name}"
        self.history.append({"start_time":date_time, "action":RobotAction.Place, "position":position_str})
           
        return True
    
    
    def place_success(self, date_time:datetime, target_module:Module, slot_name):
        if not self.get_occupied_count():
            print(f"{target_module.ID} has already Wafer.({target_module.slots})")
            return False
        
        free_slot_list = target_module.get_free_slot_list()
        if not free_slot_list:
            print(f"{target_module.ID} doesn't have a free slot.")
            return False
        
        if slot_name not in free_slot_list:
            slot_name = free_slot_list[-1]
        
        if slot_name in free_slot_list and free_slot_list:
            wafer = self.remove_wafer(date_time)
            success = target_module.add_wafer(date_time, wafer, slot_name)
            
            last_index = -1
            for index in range(len(self.history)-1, -1, -1):
                if self.history[index]["action"] == RobotAction.Place:
                    last_index = index
                    break
            
            self.history[last_index]["end_time"] = date_time
            
            if isinstance(wafer, Wafer) and success:
                wafer.set_state(date_time, target_module.ID)
                return True
            
        print(f"{target_module.ID} doesn't have a {slot_name} in (occupied: {free_slot_list} / Total: {target_module.slot_list})")
        
        return False
    
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["start_time"] <= date_time:
                if date_time < record["end_time"]:
                    return record["action"], record["position"], (date_time - record["start_time"]).seconds, (record["end_time"] - record["start_time"]).seconds
                else:
                    return RobotAction.Wait, self.ID, (date_time - record["end_time"]).seconds, 0
            
        return RobotAction.Wait, self.ID, 0, 0
              
              
                    
class TM:
    def __init__(self, id, arm_list):
        self.ID = id
        self.arm_list = arm_list
        self.arm = { arm_id : Arm(f"{self.ID}-{arm_id}") for arm_id in arm_list }
    
    def pick_start(self, arm_id, date_time:datetime, source_module:Module, slot_name):
        return self.arm[arm_id].pick_start(date_time, source_module, slot_name)
        
    def pick_success(self, arm_id, date_time:datetime, source_module:Module, slot_name):
        return self.arm[arm_id].pick_success(date_time, source_module, slot_name)
        
    def place_start(self, arm_id, date_time:datetime, target_module:Module, slot_name):
        return self.arm[arm_id].place_start(date_time, target_module, slot_name)
        
    def place_success(self, arm_id, date_time:datetime, target_module:Module, slot_name):
        return self.arm[arm_id].place_success(date_time, target_module, slot_name)
        
        
class LP(Module):
    def __init__(self, LP_id):
        super().__init__(LP_id, [i+1 for i in range(25)])
        self.slots = {wafer_id+1:Wafer(self.ID, wafer_id+1, WaferStatus.Empty) for wafer_id in range(25)}
        self.history = []
        
    def start(self, date_time:datetime, recipe_name):
        self.history.append({"recipe":recipe_name, "start_time":date_time})
        
    def end(self, date_time:datetime):
        self.history[-1]["end_time"] = date_time
        for slot_name in self.slots:
            self.slots[slot_name].set_state(date_time, self.ID, WaferStatus.Empty)
        
    def load(self, date_time:datetime, slot_list=[]):
        for slot_name in slot_list:
            self.slots[slot_name].set_state(date_time, self.ID, WaferStatus.Unprocessed)
            
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["start_time"] <= date_time:
                end_time = record.get("end_time", date_time)
                if date_time < end_time:
                    return record["recipe"]
                else:
                    return ""
        return ""
        
    def get_history(self):
        return {wafer_id:wafer.history for wafer_id, wafer in self.slots.items() if isinstance(wafer, Wafer)}

    


class EtcherSystem:
    def __init__(self, n_PM=5, n_WAFER=25, n_LP=3, n_BM=2, n_ST=2):
        # self.wafer_list = {f"{wafer_id + 1}":Wafer(LP_id, wafer_id + 1) for wafer_id in range(n_WAFER) for LP_id in range(n_LP)}
        self.PM = {f"PM{PM_id+1}":PM(f"PM{PM_id+1}") for PM_id in range(n_PM)}
        self.LP = {f"LP{LP_id+1}":LP(f"LP{LP_id+1}") for LP_id in range(n_LP)}
        self.BM = {f"BM{BM_id+1}":Module(f"BM{BM_id+1}", [1, 2]) for BM_id in range(n_BM)}
        self.ST = {f"ST{ST_id+1}":Module(f"ST{ST_id+1}", [i + 1 for i in range(25)]) for ST_id in range(n_ST)}
        self.AL = {"AL":AL("AL")}
        self.VTM = TM("VTM", ["A", "B"])
        self.ATM = TM("ATM", ["A", "B"])
        
        self.lot_log = LotLog()
        
    def load(self, lot_log_path):
        self.lot_log.load(lot_log_path)
        # with open("ex.log", "w") as f:
        #     for k, v in self.lot_log.items():
        #         f.write(f"{k}, {v}\n")  
        
    
    def apply_log(self):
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
                
                if task == Task.RecipeStart:
                    self.LP[LP_ID].start(date_time, recipe)
                elif task == Task.RecipeEnd:
                    self.LP[LP_ID].end(date_time)
                elif task == Task.Mapping:
                    self.LP[LP_ID].load(date_time, slot_list)
                elif task == Task.PickStart:
                    getattr(self, TM_ID).pick_start(ARM_ID, date_time, getattr(self, Module_Name)[Module_ID], Wafer_ID)
                elif task == Task.PickSuccess:
                    result = getattr(self, TM_ID).pick_success(ARM_ID, date_time, getattr(self, Module_Name)[Module_ID], Wafer_ID)
                    if not result:
                        print(f"{date_time} [Pick] Robot:{TM_ID}-{ARM_ID}, Module:{Module_Name}-{Module_ID}, Wafer:{Wafer_ID} -> {"success"if result else "Fail"}")
                elif task == Task.PlaceStart:
                    getattr(self, TM_ID).place_start(ARM_ID, date_time, getattr(self, Module_Name)[Module_ID], Wafer_ID)
                elif task == Task.PlaceSuccess:
                    result = getattr(self, TM_ID).place_success(ARM_ID, date_time, getattr(self, Module_Name)[Module_ID], Wafer_ID)
                    if not result :
                        print(f"{date_time} [Place] Robot:{TM_ID}-{ARM_ID}, Module:{Module_Name}-{Module_ID}, Wafer:{Wafer_ID} -> {"success"if result else "Fail"}")
                elif task == Task.AlignStart:
                    getattr(self, Module_Name)[Module_ID].process_start(date_time)
                elif task == Task.AlignSuccess:
                    getattr(self, Module_Name)[Module_ID].process_end(date_time)
                elif task == Task.ProcessStart:
                    result = getattr(self, Module_Name)[Module_ID].process_start(date_time, process)
                elif task == Task.ProcessEnd:
                    result = getattr(self, Module_Name)[Module_ID].process_end(date_time, process)
                    
                    
    def get_state_at_time(self, date_time:datetime):
        recipe_state = {f"{LP_id}": lp.get_state_at_time(date_time) for LP_id, lp in self.LP.items()}
        wafer_state = {f"{LP_id}-{Wafer_id}":wafer.get_state_at_time(date_time) for LP_id, lp in self.LP.items() for Wafer_id, wafer in lp.slots.items() }
        pm_state = {PM_id:pm.get_state_at_time(date_time) for PM_id, pm in self.PM.items()}
        al_state = {AL_id:al.get_state_at_time(date_time) for AL_id, al in self.AL.items()}
        atm_state = {f"ATM-{arm_id}":self.ATM.arm[arm_id].get_state_at_time(date_time) for arm_id in self.ATM.arm_list}
        vtm_state = {f"VTM-{arm_id}":self.VTM.arm[arm_id].get_state_at_time(date_time) for arm_id in self.VTM.arm_list}
        
        return recipe_state, wafer_state, pm_state, al_state, atm_state, vtm_state
        
        
    def get_history(self):
        history = []
        date_times = list(self.lot_log.keys())
        if not date_times:
            return []
        for frame in range(int((date_times[-1] - date_times[0]).total_seconds())):
            date_time = date_times[0] + timedelta(seconds=frame)
            recipe_state, wafer_state, pm_state, al_state, atm_state, vtm_state = self.get_state_at_time(date_time)
            
            
            history.append({"date_time": date_time,
                            "recipe":recipe_state,
                            "wafer": wafer_state,
                            "pm": pm_state,
                            "al": al_state,
                            "atm": atm_state,
                            "vtm": vtm_state,
                            })
        return history