import pytest
from datetime import datetime, timedelta

from EtcherSystem import Wafer, Module, PM, AL, Arm, TM, LP, EtcherSystem
from utils import WaferStatus, PMProcess, RobotAction

def test_wafer_state_history():
    w = Wafer("LP1", 1)
    now = datetime.now()
    w.set_state(now, "LP1", WaferStatus.Unprocessed)
    w.set_state(now + timedelta(seconds=10), "PM1", WaferStatus.Processing)
    assert w.history[0]["status"] == WaferStatus.Unprocessed
    assert w.history[1]["position"] == "PM1"
    # 특정 시점 상태 확인
    pos, state = w.get_state_at_time(now + timedelta(seconds=5))
    assert pos == "LP1"
    assert state == WaferStatus.Unprocessed

def test_module_add_remove_wafer():
    m = Module("BM1", [1,2])
    w = Wafer("LP1", 1)
    now = datetime.now()
    ok = m.add_wafer(now, w, 1)
    assert ok
    assert m.slots[1] == w
    removed = m.remove_wafer(now, 1)
    assert removed == w
    assert m.slots[1] is None

def test_pm_processing():
    pm = PM("PM1")
    w = Wafer("LP1", 1)
    now = datetime.now()
    pm.add_wafer(now, w, 0)
    started = pm.process_start(now, PMProcess.Main)
    assert started
    assert pm.history[-1]["process"] == PMProcess.Main
    ended = pm.process_end(now + timedelta(seconds=10))
    assert ended
    assert w.status == WaferStatus.Processed

def test_al_aligning():
    al = AL("AL1")
    w = Wafer("LP1", 2)
    now = datetime.now()
    al.add_wafer(now, w, 0)
    started = al.process_start(now)
    assert started
    ended = al.process_end(now + timedelta(seconds=5))
    assert ended
    assert al.history[-1]["end_time"] == now + timedelta(seconds=5)

def test_arm_pick_place():
    m_src = Module("BM1", [1])
    m_dst = Module("BM2", [1])
    w = Wafer("LP1", 1)
    now = datetime.now()
    m_src.add_wafer(now, w, 1)
    arm = Arm("ATM-A")
    # pick
    pick_ok = arm.pick_start(now, m_src, 1)
    assert pick_ok
    pick_succ = arm.pick_success(now + timedelta(seconds=1), m_src, 1)
    assert pick_succ
    # place
    place_ok = arm.place_start(now + timedelta(seconds=2), m_dst, 1)
    assert place_ok
    place_succ = arm.place_success(now + timedelta(seconds=3), m_dst, 1)
    assert place_succ
    assert m_dst.slots[1] == w

def test_lp_load():
    lp = LP("LP1")
    now = datetime.now()
    lp.load(now, [1,2,3])
    assert lp.slots[1].status == WaferStatus.Unprocessed
    assert lp.slots[3].status == WaferStatus.Unprocessed

def test_etchersystem_basic_flow():
    system = EtcherSystem(n_PM=2, n_WAFER=5, n_LP=1, n_BM=1, n_ST=1)
    now = datetime.now()
    lp = system.LP["LP1"]
    lp.load(now, [1,2])
    w1 = lp.slots[1]
    w2 = lp.slots[2]
    # Transfer wafer1 to BM1 using ATM
    arm = system.ATM.arm["A"]
    arm.pick_start(now, lp, 1)
    arm.pick_success(now + timedelta(seconds=1), lp, 1)
    arm.place_start(now + timedelta(seconds=2), system.BM["BM1"], 0)
    arm.place_success(now + timedelta(seconds=3), system.BM["BM1"], 0)
    assert system.BM["BM1"].slots[0] == w1

