from enum import Enum, auto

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
    
