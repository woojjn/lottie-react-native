from enum import Enum, auto
from datetime import datetime

class WaferStatus(Enum):
    Empty=0
    Unprocessed=auto()
    Processing=auto()
    Processed=auto()
    
class PMProcess(Enum):
    Idle=0
    Pre=auto()
    Main=auto()
    Post=auto()
    End=auto()
    
class RobotAction(Enum):
    Wait=0
    Pick=auto()
    Place=auto()
    Move=auto()
    

class Wafer:
    def __init__(self, LP_id="", wafer_id=0, status=WaferStatus.Unprocessed):
        self.LP_ID = LP_id
        self.WAFER_ID = wafer_id
        self.history = []
        self.status = status
        
    def set_state(self, date_time:datetime, position, state=None):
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
        return self.LP_id, WaferStatus.Empty


class Module:
    def __init__(self, id, slot_list=[0]):
        self.ID = id
        self.CAPACITY = len(slot_list)
        self.slot_list = slot_list
        self.slots = {name + 1:None for name in slot_list}
        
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
            self.slots[slot_name] = None
            return self.slots[slot_name]
        
        print(f"Slot {slot_name} in {self.ID} is empty or invalid.")
        return None
        
    def get_occupied_count(self):
        return sum(1 for slot in self.slots if slot is not None)
    
    def get_free_count(self):
        return self.CAPACITY - self.get_occupied_count()
    
    def get_free_slot_list(self):
        return [i for i, slot in enumerate(self.slots) if slot is None]
    
    def get_occupied_slot_list(self):
        return [i for i, slot in enumerate(self.slots) if slot is not None]
    
    
class PM(Module):
    def __init__(self, PM_id):
        super().__init__(PM_id, 1)
        self.history = []
        
    def set_process_start(self, date_time:datetime, process:PMProcess):
        self.history.append({
                "start_time":date_time,
                "process":process
            }
        )
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        if wafer != None:
            wafer.set_state(date_time, self.ID, WaferStatus.Processing)
            
        return True
        
    def set_process_end(self, date_time:datetime):
        if not self.history or "start_time" not in self.history[-1]:
            print(f"PM({self.PM_ID}) has not started processing yet.")
            return False
        self.history[-1]["end_time"] = date_time
        
        wafer = None
        occupied_slot_list = self.get_occupied_slot_list()
        if occupied_slot_list:
            wafer = self.slots[occupied_slot_list[-1]]
        if wafer != None:
            wafer.set_state(date_time, self.ID, WaferStatus.Processed)
        
        return True
    
    def remove_wafer(self, date_time:datetime, slot_name=None):
        super().remove_wafer(date_time, slot_name)
        if not self.history or "start_time" not in self.history[-1]:
            print(f"PM({self.PM_ID}) has not started processing yet.")
            return False
        self.history[-1]["pickup_time"] = date_time
        
        return True
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["start_time"] <= date_time:
                if date_time <= record["end_time"]:
                    return record["process"], date_time - record["start_time"], record["end_time"] - record["start_time"]
                
                elif date_time <= record["pickup_time"]:
                    return PMProcess.End, date_time - record["start_time"], record["end_time"] - record["start_time"]
                
                else:
                    return PMProcess.Idle, 0, 0            
            
        return PMProcess.Idle, 0, 0

    

class Arm(Module):
    def __init__(self, arm_id):
        super().__init__(arm_id, capacity=1)
        self.history = []
        
    def pick_start(self, date_time:datetime, source_module:Module, slot_name):
        position_str = f"{source_module.ID}" if source_module.CAPACITY == 1 else f"{source_module.ID}-{slot_name}"
        
        if not self.get_free_count():
            return False
        
        occupied_slot_list = source_module.get_occupied_slot_list()
        if slot_name not in occupied_slot_list and occupied_slot_list:
            slot_name = occupied_slot_list[-1]
        
        if slot_name in occupied_slot_list and occupied_slot_list:
            self.history.append({"start_time":date_time, "action":RobotAction.Pick, "position":position_str})

            return True
        
        return False
        
    def pick_success(self, date_time:datetime, source_module:Module, slot_name):
        
        
        if not self.get_free_count():
            return False
        
        occupied_slot_list = source_module.get_occupied_slot_list()
        if slot_name not in occupied_slot_list and occupied_slot_list:
            slot_name = occupied_slot_list[-1]
        
        if slot_name in occupied_slot_list and occupied_slot_list:
            wafer = source_module.remove_wafer(date_time, slot_name)
            success = self.add_wafer(date_time, wafer)
            self.history[-1]["end_time"] = date_time
            
            if wafer is Wafer and success:
                wafer.set_state(date_time, self.ID)
                
                
                return True
        
        return False
    
    
    def place_start(self, date_time:datetime, target_module:Module, slot_name):
        position_str = f"{target_module.ID}" if target_module.CAPACITY == 1 else f"{target_module.ID}-{slot_name}"
        
        if not self.get_occupied_count():
            return False
        
        free_slot_list = target_module.get_free_slot_list()
        if slot_name not in free_slot_list and free_slot_list:
            slot_name = free_slot_list[-1]
        
        if slot_name in free_slot_list and free_slot_list:
            self.history.append({"start_time":date_time, "action":RobotAction.Place, "position":position_str})

            return True
        
        return False
    
    
    def place_success(self, date_time:datetime, target_module:Module, slot_name):
        if not self.get_occupied_count():
            return False
        
        free_slot_list = target_module.get_free_slot_list()
        if slot_name not in free_slot_list and free_slot_list:
            slot_name = free_slot_list[-1]
        
        if slot_name in free_slot_list and free_slot_list:
            wafer = self.remove_wafer(date_time)
            success = target_module.add_wafer(date_time, wafer, slot_name)
            self.history[-1]["end_time"] = date_time
            
            if wafer is Wafer and success:
                wafer.set_state(date_time, target_module.ID)
                return True
        
        return False
    
    
    def get_state_at_time(self, date_time:datetime):
        for record in reversed(self.history):
            if record["start_time"] <= date_time:
                if date_time <= record["end_time"]:
                    return record["action"], record["position"], date_time - record["start_time"], record["end_time"] - record["start_time"]
                else:
                    return RobotAction.Wait, self.ID, date_time - record["start_time"], record["end_time"] - record["start_time"]
            
        return RobotAction.Wait, self.ID, 0, 0
              
              
                    
class TM:
    def __init__(self, id, arm_list):
        self.ID = id
        self.arm = { arm_id : Arm(f"{self.ID}-{arm_id}") for arm_id in arm_list }
        
        
class LP(Module):
    def __init__(self, LP_id):
        super().__init__(LP_id, [i+1 for i in range(25)])
        
    def flush(self):
        self.slots = {wafer_id+1:Wafer(self.ID, wafer_id+1, WaferStatus.Empty) for wafer_id in range(25)}
        
    def load(self):
        self.slots = {wafer_id+1:Wafer(self.ID, wafer_id+1, WaferStatus.Unprocessed) for wafer_id in range(25)}


# class VTM(TM):
#     def __init__(self, arm_list):
#         super().__init__(arm_list)

# class ATM(TM):
#     def __init__(self, arm_list):
#         super().__init__(arm_list)




class EtcherSystem:
    def __init__(self, n_PM=5, n_WAFER=25, n_LP=3, n_BM=2, n_ST=2):
        self.wafer_list = {f"LP{LP_id+1}":{f"{wafer_id + 1}":Wafer(wafer_id + 1) for wafer_id in range(n_WAFER)} for LP_id in range(n_LP)}
        self.PM = {f"PM{PM_id+1}":PM(f"PM{PM_id+1}") for PM_id in range(n_PM)}
        self.LP = {f"LP{LP_id+1}":LP(f"LP{LP_id+1}") for LP_id in range(n_LP)}
        self.BM = {f"BM{BM_id+1}":Module(f"BM{BM_id+1}") for BM_id in range(n_BM)}
        self.ST = {f"ST{ST_id+1}":Module(f"ST{ST_id+1}") for ST_id in range(n_ST)}
        self.AL = Module("AL")
        self.VTM = TM(["A", "B"])
        self.ATM = TM(["A", "B"])
        
        
        
        
        