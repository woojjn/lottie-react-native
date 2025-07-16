from enum import Enum, auto

class Task(Enum):
    RecipeStart=0
    RecipeEnd=auto()
    Mapping=auto()
    PickStart=auto()
    PickSuccess=auto()
    PlaceStart=auto()
    PlaceSuccess=auto()
    AlignStart=auto()
    AlignSuccess=auto()
    ProcessStart=auto()
    ProcessEnd=auto()
    
class WaferStatus(Enum):
    Empty=0
    Unprocessed=auto()
    Processing=auto()
    Processed=auto()
    
class PMProcess(Enum):
    Standby=0
    Pre=auto()
    PreEnd=auto()
    Main=auto()
    MainEnd=auto()
    Post=auto()
    PostEnd=auto()
    
class RobotAction(Enum):
    Wait=0
    Pick=auto()
    Place=auto()
    Move=auto()
    
PROCESS_COLORS = {
    PMProcess.Pre: "#00BFFF",
    PMProcess.PreEnd: "#00ff00",
    PMProcess.Main: "#7B2FF2",
    PMProcess.MainEnd: "#BBBBBB",
    PMProcess.Post: "#ffa500",
    PMProcess.PostEnd: "#008000",
}


POSITION_COLORS = {
    # Load Ports - 동일한 색상
    "LP1": "#c0c000",
    "LP2": "#c0c000",
    "LP3": "#c0c000",

    # Transfer Modules - 회색 계열로 유사하게
    "ATM-A": "#a0a0a0",  # 연회색
    "ATM-B": "#909090",  # ATM-A보다 약간 어두운 회색
    "VTM-A": "#707070",  # 중간 회색
    "VTM-B": "#505050",  # 진한 회색

    # Aligner
    "AL": "#f0bec8",

    # Buffer Modules
    "BM1": "#1950ff",
    "BM2": "#829fbd",

    # Process Modules - 뚜렷하게 구분
    "PM1": "#3B82F6",
    "PM2": "#10B981",
    "PM3": "#F59E0B",
    "PM4": "#EF4444",
    "PM5": "#8B5CF6",
}
