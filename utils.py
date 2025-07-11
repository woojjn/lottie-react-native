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
    
