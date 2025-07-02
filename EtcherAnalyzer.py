# etcher_analyzer.py

import re
from datetime import datetime, timedelta

# --- Constants ---
# 로그에서 사용되는 주요 패턴 및 키워드 정의
WAFER_SLOTS_ST1 = 25 # ST1 (Storage 1)의 Wafer 개수
WAFER_SLOTS_ST2 = 50 # ST2 (Storage 2)의 Wafer 개수

# --- Helper Functions ---
def parse_log_line(line):
    """
    로그 한 줄을 파싱하여 날짜, 시간, Lot ID, 메시지를 반환합니다.
    로그 형식: YYYY/MM/DD HH:MM:SS LOTID Message
    """
    try:
        parts = line.split(maxsplit=3) # 날짜, 시간, Lot ID, 메시지로 분리
        date_str, time_str, lot_id_str, message = parts[0], parts[1], parts[2], parts[3]

        year, month, day = map(int, date_str.split('/'))
        hour, minute, second = map(int, time_str.split(':'))
        date_time = datetime(year, month, day, hour, minute, second)

        return date_time, lot_id_str, message
    except (ValueError, IndexError) as e:
        # print(f"Error parsing log line: {line.strip()} - {e}")
        return None, None, None

# --- Device Components Classes ---

class Wafer:
    """개별 웨이퍼의 상태 및 이동 경로를 기록하는 클래스."""
    def __init__(self, wafer_id):
        self.wafer_id = wafer_id
        # 각 항목: (datetime, current_location, current_status, is_processed)
        self.history = []
        self.is_processed = False # 레시피가 완료되었는지 여부

    def set_state(self, date_time, location, status, is_processed_event=False):
        """웨이퍼의 현재 상태를 기록합니다."""
        self.history.append({
            "timestamp": date_time,
            "location": location,
            "status": status,
            "is_processed": self.is_processed # 이 시점의 전체 레시피 완료 여부
        })
        if is_processed_event:
            self.is_processed = True

    def get_state_at_time(self, query_time):
        """특정 시점의 웨이퍼 위치와 상태를 반환합니다."""
        # 최신 상태부터 역순으로 검색하여 해당 시점의 상태를 찾음
        for record in reversed(self.history):
            if record["timestamp"] <= query_time:
                return record["location"], record["status"], record["is_processed"]
        return "Unknown", "Unknown", False # 로그 시작 시점 이전 또는 기록 없음

class Lot:
    """하나의 Lot (25개 웨이퍼)을 관리하는 클래스."""
    def __init__(self, lot_id, num_wafers=25):
        self.lot_id = lot_id
        self.wafers = {wafer_id: Wafer(wafer_id) for wafer_id in range(1, num_wafers + 1)}
        self.start_time = None
        self.end_time = None
        self.current_recipe = None

    def set_wafer_state(self, wafer_id, date_time, location, status, is_processed_event=False):
        """특정 웨이퍼의 상태를 업데이트합니다."""
        if wafer_id in self.wafers:
            self.wafers[wafer_id].set_state(date_time, location, status, is_processed_event)
        else:
            print(f"Warning: Wafer {wafer_id} not found in Lot {self.lot_id}")

    def set_recipe_start(self, date_time, recipe_name):
        """Lot의 레시피 시작을 기록하고 모든 웨이퍼 상태를 초기화합니다."""
        self.start_time = date_time
        self.current_recipe = recipe_name
        for wafer in self.wafers.values():
            # 레시피 시작 시 모든 웨이퍼의 is_processed를 False로 초기화
            wafer.is_processed = False
            wafer.set_state(date_time, "LOT_BUFFER", "Recipe Start")

    def set_recipe_end(self, date_time):
        """Lot의 레시피 종료를 기록합니다."""
        self.end_time = date_time
        for wafer in self.wafers.values():
            wafer.set_state(date_time, "LOT_BUFFER", "Recipe End", is_processed_event=True) # 레시피 종료 시 모든 웨이퍼 처리 완료

    def get_wafer_state(self, wafer_id, query_time):
        """특정 웨이퍼의 특정 시점 상태를 반환합니다."""
        if wafer_id in self.wafers:
            return self.wafers[wafer_id].get_state_at_time(query_time)
        return "Invalid Wafer", "Invalid Wafer", False

class PM:
    """개별 PM (Process Module)의 상태 및 가동 시간을 기록하는 클래스."""
    def __init__(self, pm_id):
        self.pm_id = pm_id
        # 각 항목: (start_time, end_time, status)
        self.activity_log = []
        self.current_status = "IDLE"
        self._last_status_change_time = None

    def set_status(self, date_time, new_status, wafer_id=None):
        """PM의 상태를 업데이트합니다."""
        if self.current_status != new_status:
            # 이전 활동 기록 종료
            if self._last_status_change_time is not None:
                if not self.activity_log or self.activity_log[-1]["end_time"] is not None:
                    # 새로운 활동 시작을 의미
                    self.activity_log.append({
                        "start_time": self._last_status_change_time,
                        "end_time": date_time, # 현재 시점을 이전 활동의 종료 시점으로 기록
                        "status": self.current_status,
                        "wafer_id": None # 이전 활동에 대한 웨이퍼 ID는 알 수 없음
                    })
                else: # 마지막 활동이 아직 끝나지 않았다면 현재 시점으로 종료
                    self.activity_log[-1]["end_time"] = date_time


            # 새 활동 시작
            self._last_status_change_time = date_time
            self.current_status = new_status

            # 'Processing' 상태일 때만 wafer_id를 기록
            if new_status == "PROCESSING":
                self.activity_log.append({
                    "start_time": date_time,
                    "end_time": None, # 아직 종료되지 않음
                    "status": new_status,
                    "wafer_id": wafer_id
                })
            else: # 다른 상태 (IDLE, WAITING 등)
                if new_status == "IDLE":
                    # 이전 PROCESSING 상태가 종료되었을 때, 해당 활동의 end_time 업데이트
                    if self.activity_log and self.activity_log[-1]["status"] == "PROCESSING" and self.activity_log[-1]["end_time"] is None:
                        self.activity_log[-1]["end_time"] = date_time
                # 새로운 IDLE 또는 다른 상태 시작
                self.activity_log.append({
                    "start_time": date_time,
                    "end_time": None,
                    "status": new_status,
                    "wafer_id": None
                })
        elif self.current_status == new_status and new_status == "PROCESSING" and self.activity_log and self.activity_log[-1]["end_time"] is None:
            # 같은 PROCESSING 상태가 계속되는 경우, 마지막 활동의 종료 시간을 업데이트하지 않음
            pass
        elif self.current_status == "IDLE" and new_status == "IDLE":
             # IDLE 상태가 연속되는 경우, 새로운 활동을 추가하지 않음
             pass

    def get_status_at_time(self, query_time):
        """특정 시점의 PM 상태와 처리 중인 웨이퍼 ID를 반환합니다."""
        for activity in reversed(self.activity_log):
            if activity["start_time"] <= query_time:
                if activity["end_time"] is None or activity["end_time"] >= query_time:
                    return activity["status"], activity.get("wafer_id")
        return "IDLE", None # 로그 시작 전 또는 활동 없음

    def get_process_time(self):
        """총 가공 시간을 계산합니다."""
        total_processing_time = timedelta(0)
        for activity in self.activity_log:
            if activity["status"] == "PROCESSING" and activity["end_time"]:
                total_processing_time += (activity["end_time"] - activity["start_time"])
        return total_processing_time

# --- Main Etcher Class ---

class VMEtcher:
    """Etcher 장비 전체를 나타내며, 로그 파싱 및 장비 상태 추적을 담당하는 클래스."""

    # 로그 패턴 정규식 정의
    LOG_PATTERNS = {
        "Recipe_Start": re.compile(r"Run Recipe (\w+) Read Start.*"),
        "Recipe_End": re.compile(r"Scheduler System Complete.*"),
        "Pick": re.compile(r"(\w+) Handling (\w+) Start from (\w+?\(.*?\)).*"),
        "Place": re.compile(r"(\w+) Handling (\w+) Start to (\w+?\(.*?\)).*"),
        "GotoBM": re.compile(r"(\w+) Handling (\w+) Goto (\w+?\(.*?\)).*"),
        "Align": re.compile(r"(FM) Handling Running at ((AL)).*"),
        "Process_Start": re.compile(r"(PM) (Pre|Post|Process Start) at (PM\d+).*"),
        "Process_End": re.compile(r"(PM) (Pre|Post|Process End) at (PM\d+).*"),
        "Wafer_ID_Extract": re.compile(r".*\s+(\d+)")
    }

    def __init__(self, system_id="VM", n_PM=5, n_Lot=3):
        self.system_id = system_id
        self.pm_list = {f"PM{pm_id}": PM(f"PM{pm_id}") for pm_id in range(1, n_PM + 1)}
        self.lot_list = {f"LOT{lot_id}": Lot(f"LOT{lot_id}") for lot_id in range(1, n_Lot + 1)}
        self.system_events = [] # 시스템 전체 이벤트 기록 (e.g., Recipe Start/End)
        self.min_timestamp = None
        self.max_timestamp = None

    def _extract_wafer_id(self, message):
        """메시지에서 웨이퍼 ID를 추출합니다."""
        match = self.LOG_PATTERNS["Wafer_ID_Extract"].match(message)
        if match:
            return int(match.group(1))
        return None # 웨이퍼 ID를 찾지 못함

    def _parse_location(self, raw_location):
        """로그에서 추출된 Raw Location 문자열을 표준화된 위치로 변환합니다."""
        if "CM" in raw_location:
            return raw_location[:3].replace("CM", "LP") # CM1 -> LP1
        elif "IC:" in raw_location:
            try:
                number_str = raw_location.split(":")[-1].split(",")[0].strip()
                number = int(number_str)
                if 0 < number <= WAFER_SLOTS_ST1:
                    return "ST1"
                elif number <= WAFER_SLOTS_ST2:
                    return "ST2"
                else:
                    return "ST" # ST2 범위를 벗어난 경우
            except ValueError:
                return "Unknown_IC"
        elif "(" in raw_location:
            return raw_location[:raw_location.find("(")]
        return raw_location

    def load_lot_log(self, lot_log_path):
        """
        로그 파일을 읽어 Etcher 장비의 상태를 업데이트합니다.
        """
        try:
            with open(lot_log_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except FileNotFoundError:
            print(f"Error: Log file not found at {lot_log_path}")
            return False

        print(f"Loading logs from {lot_log_path}...")
        for line_num, line in enumerate(lines):
            date_time, lot_id, message = parse_log_line(line)
            if date_time is None:
                print(f"Skipping malformed line {line_num + 1}: {line.strip()}")
                continue

            if self.min_timestamp is None or date_time < self.min_timestamp:
                self.min_timestamp = date_time
            if self.max_timestamp is None or date_time > self.max_timestamp:
                self.max_timestamp = date_time

            # Lot ID 유효성 검사 (예: LOT1, LOT2, LOT3)
            if lot_id not in self.lot_list:
                print(f"Warning: Unknown Lot ID '{lot_id}' on line {line_num + 1}. Skipping.")
                continue
            
            current_lot = self.lot_list[lot_id]
            wafer_id = self._extract_wafer_id(message)

            matched = False
            for pattern_name, pattern_re in self.LOG_PATTERNS.items():
                if pattern_name == "Wafer_ID_Extract": continue # 웨이퍼 ID 추출 패턴은 여기서 직접 사용 안함

                match = pattern_re.match(message)
                if match:
                    matched = True
                    if pattern_name == "Recipe_Start":
                        recipe_name = match.group(1)
                        current_lot.set_recipe_start(date_time, recipe_name)
                        self.system_events.append({"timestamp": date_time, "event": f"Recipe Start: {recipe_name}", "lot": lot_id})

                    elif pattern_name == "Recipe_End":
                        current_lot.set_recipe_end(date_time)
                        self.system_events.append({"timestamp": date_time, "event": "Recipe End", "lot": lot_id})

                    elif pattern_name in ["Place", "Align"]:
                        who = match.group(1)
                        what = match.group(2)
                        where = self._parse_location(match.group(3))
                        if wafer_id:
                            current_lot.set_wafer_state(wafer_id, date_time, where, what)

                    elif pattern_name == "Pick":
                        who = match.group(1)
                        what = match.group(2)
                        where = self._parse_location(match.group(3))
                        if wafer_id:
                            current_lot.set_wafer_state(wafer_id, date_time, who, what)

                    elif pattern_name == "GotoBM":
                        who = match.group(1)
                        what = match.group(2)
                        where = self._parse_location(match.group(3))
                        if wafer_id:
                            current_lot.set_wafer_state(wafer_id, date_time, what, where)
                        

                    elif pattern_name == "Process_Start":
                        who = match.group(1)
                        what = match.group(2)
                        where = self._parse_location(match.group(3))

                        pm_obj = self.pm_list.get(where)
                        if pm_obj:
                            pm_obj.set_status(date_time, what, wafer_id=wafer_id)
                        if wafer_id:
                            current_lot.set_wafer_state(wafer_id, date_time, where, what)
                        self.system_events.append({"timestamp": date_time, "event": what, "pm": where, "wafer": wafer_id, "lot": lot_id})

                    elif pattern_name == "Process_End":
                        where = match.group(3)
                        pm_obj = self.pm_list.get(where)
                        if pm_obj:
                            pm_obj.set_status(date_time, "IDLE") # 공정 종료 후 PM은 IDLE 상태로 가정
                        if wafer_id:
                            current_lot.set_wafer_state(wafer_id, date_time, where, what, is_processed_event=True)
                        self.system_events.append({"timestamp": date_time, "event": what, "pm": where, "wafer": wafer_id, "lot": lot_id})
                    break # 매치되는 패턴을 찾으면 더 이상 검사하지 않음

            # if not matched:
            #     print(f"No pattern matched for line {line_num + 1}: {message.strip()}")
        print("Log loading complete.")
        return True

    def get_current_system_state(self, query_time):
        """
        주어진 시간에 Etcher 장비의 전반적인 상태를 반환합니다.
        각 PM의 상태와 각 Lot의 각 Wafer의 위치 및 처리 상태를 포함합니다.
        """
        if query_time < self.min_timestamp or query_time > self.max_timestamp:
            print(f"Warning: Query time {query_time} is outside log range ({self.min_timestamp} - {self.max_timestamp}).")
            return None

        system_state = {
            "timestamp": query_time,
            "PM_States": {},
            "Lot_Wafer_States": {}
        }

        # PM 상태 가져오기
        for pm_id, pm_obj in self.pm_list.items():
            status, wafer_on_pm = pm_obj.get_status_at_time(query_time)
            system_state["PM_States"][pm_id] = {
                "status": status,
                "wafer_id": wafer_on_pm
            }

        # Lot 및 Wafer 상태 가져오기
        for lot_id, lot_obj in self.lot_list.items():
            system_state["Lot_Wafer_States"][lot_id] = {}
            for wafer_id, wafer_obj in lot_obj.wafers.items():
                location, status, is_processed = wafer_obj.get_state_at_time(query_time)
                system_state["Lot_Wafer_States"][lot_id][wafer_id] = {
                    "location": location,
                    "status": status,
                    "is_processed": is_processed
                }
        return system_state

    def get_state_over_time_interval(self, start_time, end_time, interval_seconds=60):
        """
        지정된 시간 간격으로 장비의 상태 변화를 스냅샷 형태로 반환합니다.
        """
        if start_time < self.min_timestamp:
            print(f"Adjusting start time from {start_time} to min_timestamp {self.min_timestamp}")
            start_time = self.min_timestamp
        if end_time > self.max_timestamp:
            print(f"Adjusting end time from {end_time} to max_timestamp {self.max_timestamp}")
            end_time = self.max_timestamp

        current_time = start_time
        states_over_time = []
        while current_time <= end_time:
            state = self.get_current_system_state(current_time)
            if state:
                states_over_time.append(state)
            current_time += timedelta(seconds=interval_seconds)
        return states_over_time

# --- Example Usage ---
if __name__ == "__main__":
    LOT_DATA_LOG_PATHs = [
        "250626_C607_MPH_Delay/Lot Log/092606/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/094838/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/101241/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/103606/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/110031/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/112441/lotdata.log",
        "250626_C607_MPH_Delay/Lot Log/114803/lotdata.log",
    ]
        
    vm_etcher = VMEtcher("LeoWH", 5, 3)

    for log_path in LOT_DATA_LOG_PATHs[:1]:
        vm_etcher.load_lot_log(log_path)

    print(vm_etcher.get_current_system_state(datetime(2025, 6, 21, 9, 43, 17)))

    # for event in vm_etcher.system_events:
        # print(event)