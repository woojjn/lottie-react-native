import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from datetime import datetime, timedelta

from EtcherAnalyzer import VMEtcher, parse_log_line, PM, Lot, Wafer

N_PM = 5
N_LOT = 3
N_WAFER = 25

PM_COLOR = "darkblue"
BM_COLOR = "olivedrab"
ST_COLOR = "purple"
AL_COLOR = "darkorange"
TM_COLOR = "gray"
LP_COLOR = "lightblue"

COLOR_WAFER_NORMAL = "#118dee"
COLOR_WAFER_PROCESSING = "green"
COLOR_WAFER_COMPLETED = "#ee6d10" 


# --- Plotting Setup ---
def setup_plot_elements(ax):
    """
    Sets up the static elements of the plot (equipment locations, labels).

    Args:
        ax (matplotlib.axes.Axes): The axes object to draw on.

    Returns:
        dict: A dictionary mapping equipment names (e.g., "PM1", "LOT1_WAFER_POS_1")
              to their (x, y) coordinates for drawing.
    """
    # 원형 PM 배치 계산
    pm_radius = 1.0 # PM이 위치할 가상의 원 반지름
    rad_offset = np.deg2rad(90) # PM1이 위쪽에 오도록 시작 각도 조정
    angle_step = np.deg2rad(360 / N_PM)

    equipment_positions = {}

    # PM 배치
    for i in range(N_PM):
        angle = angle_step * i + rad_offset
        x_pm = pm_radius * np.cos(angle)
        y_pm = pm_radius * np.sin(angle)
        equipment_positions[f"PM{i + 1}"] = (x_pm, y_pm)
        ax.text(x_pm, y_pm + 0.15, f"PM{i + 1}", ha='center', va='bottom', fontsize=10, fontweight="bold")
        ax.add_patch(plt.Rectangle((x_pm - 0.1, y_pm - 0.1), 0.2, 0.2, color=PM_COLOR, alpha=0.7, zorder=1))

    # BM, FM, TM, AL, ST 배치 (좌표는 필요에 따라 조정)
    equipment_positions["BM1"] = (-0.4, -1.5)
    ax.text(equipment_positions["BM1"][0], equipment_positions["BM1"][1] + 0.15, "BM1", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Rectangle((equipment_positions["BM1"][0] - 0.1, equipment_positions["BM1"][1] - 0.1), 0.2, 0.2, color=BM_COLOR, alpha=0.7, zorder=1))

    equipment_positions["BM2"] = (0.4, -1.5)
    ax.text(equipment_positions["BM2"][0], equipment_positions["BM2"][1] + 0.15, "BM2", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Rectangle((equipment_positions["BM2"][0] - 0.1, equipment_positions["BM2"][1] - 0.1), 0.2, 0.2, color=BM_COLOR, alpha=0.7, zorder=1))

    equipment_positions["FM"] = (0, 0) # 중앙
    ax.text(equipment_positions["FM"][0], equipment_positions["FM"][1] + 0.15, "FM", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Circle(equipment_positions["FM"], 0.15, color=TM_COLOR, alpha=0.7, zorder=1)) # FM은 원으로 표현

    equipment_positions["TM1"] = (0, -2.0)
    ax.text(equipment_positions["TM1"][0], equipment_positions["TM1"][1] + 0.15, "TM1", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Circle(equipment_positions["TM1"], 0.15, color=TM_COLOR, alpha=0.7, zorder=1))

    equipment_positions["AL"] = (0.8, -2.2)
    ax.text(equipment_positions["AL"][0], equipment_positions["AL"][1] + 0.15, "AL", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Rectangle((equipment_positions["AL"][0] - 0.1, equipment_positions["AL"][1] - 0.1), 0.2, 0.2, color=AL_COLOR, alpha=0.7, zorder=1))

    equipment_positions["ST1"] = (-1.0, -2.5)
    ax.text(equipment_positions["ST1"][0], equipment_positions["ST1"][1] + 0.15, "ST1", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Rectangle((equipment_positions["ST1"][0] - 0.1, equipment_positions["ST1"][1] - 0.1), 0.2, 0.2, color=ST_COLOR, alpha=0.7, zorder=1))

    equipment_positions["ST2"] = (1.0, -2.5)
    ax.text(equipment_positions["ST2"][0], equipment_positions["ST2"][1] + 0.15, "ST2", ha='center', va='bottom', fontsize=10, fontweight="bold")
    ax.add_patch(plt.Rectangle((equipment_positions["ST2"][0] - 0.1, equipment_positions["ST2"][1] - 0.1), 0.2, 0.2, color=ST_COLOR, alpha=0.7, zorder=1))

    # Lot (LP, Load Port) 배치 및 웨이퍼 슬롯
    lot_base_y = -3.0 # Lot들이 놓일 Y축 기준
    lot_x_spacing = 0.6 # Lot 간 X축 간격

    for i in range(1, N_LOT + 1):
        lot_center_x = (i - (N_LOT + 1) / 2) * lot_x_spacing # 중앙에 Lot들이 오도록 조정
        
        # Lot 영역 그리기 (크게 LP1, LP2 등으로 표시)
        lot_label = f"LP{i}" # Lot을 로드 포트(LP)로 표시
        equipment_positions[lot_label] = (lot_center_x, lot_base_y)
        ax.text(lot_center_x, lot_base_y + 0.35, lot_label, ha='center', fontsize=12, fontweight="bold")
        ax.add_patch(plt.Rectangle((lot_center_x - 0.3, lot_base_y - 0.25), 0.6, 0.5, facecolor=LP_COLOR, edgecolor='black', zorder=0))

        # Lot 내 25개 웨이퍼 슬롯 배치
        wafer_slot_size = 0.09
        rows = 5
        cols = 5
        slot_x_offset = -0.2
        slot_y_offset = -0.2
        
        for wafer_idx in range(N_WAFER):
            row = wafer_idx // cols
            col = wafer_idx % cols
            
            x_coord = lot_center_x + slot_x_offset + col * (wafer_slot_size + 0.01)
            y_coord = lot_base_y + slot_y_offset + row * (wafer_slot_size + 0.01)
            
            # 각 웨이퍼 슬롯의 좌표를 기록. 예를 들어 "LOT1_WAFER_POS_1"
            equipment_positions[f"LOT{i}_WAFER_POS_{wafer_idx + 1}"] = (x_coord, y_coord)
            # 웨이퍼 슬롯을 나타내는 작은 사각형
            ax.add_patch(plt.Rectangle((x_coord - wafer_slot_size/2, y_coord - wafer_slot_size/2), 
                                       wafer_slot_size, wafer_slot_size, color='lightgray', zorder=0))
    
    # 그래프 범위 설정
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-3.5, 1.5)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off') # 축 제거

    return equipment_positions

def update_animation(frame, etcher_states, ax, equipment_positions, wafer_patches):
    """
    애니메이션의 각 프레임을 업데이트하는 함수.
    """
    ax.clear() # 이전 프레임의 내용을 지웁니다.
    
    # 정적 요소 다시 그리기
    equipment_positions_updated = setup_plot_elements(ax) # 매 프레임마다 정적 요소 다시 그리기
    
    if frame >= len(etcher_states):
        return [] # 모든 프레임 재생 완료

    state = etcher_states[frame]
    current_time = state["timestamp"]

    ax.set_title(f"Etcher Status at: {current_time.strftime('%Y-%m-%d %H:%M:%S')}", fontsize=14, fontweight='bold')

    # 웨이퍼 패치 업데이트 (모든 웨이퍼를 초기화 후 다시 그리는 방식)
    new_wafer_patches = []
    
    for lot_id_str, wafer_states in state["Lot_Wafer_States"].items():
        lot_num = int(lot_id_str.replace("LOT", ""))
        for wafer_id_int, wafer_state in wafer_states.items():
            location = wafer_state["location"]
            status = wafer_state["status"]
            is_processed = wafer_state["is_processed"]

            wafer_color = COLOR_WAFER_NORMAL # 기본색
            if status == "Process Start":
                wafer_color = COLOR_WAFER_PROCESSING
            elif is_processed:
                wafer_color = COLOR_WAFER_COMPLETED # 처리 완료된 웨이퍼

            # 웨이퍼의 위치를 찾아서 그림
            x, y = None, None
            if location in equipment_positions_updated:
                x, y = equipment_positions_updated[location]
            elif location.startswith("LOT"): # LOT 내부의 웨이퍼 슬롯
                slot_key = f"LOT{lot_num}_WAFER_POS_{wafer_id_int}"
                if slot_key in equipment_positions_updated:
                    x, y = equipment_positions_updated[slot_key]
                else: # Lot에 있지만 특정 슬롯 위치를 찾을 수 없는 경우 Lot 중앙에 표시
                    x, y = equipment_positions_updated[f"LP{lot_num}"]
            
            if x is not None and y is not None:
                # 웨이퍼를 나타내는 작은 원
                wafer_patch = plt.Circle((x, y), 0.05, color=wafer_color, zorder=2, label=f"W{wafer_id_int}")
                ax.add_patch(wafer_patch)
                new_wafer_patches.append(wafer_patch)
                # 웨이퍼 ID 표시 (선택 사항, 복잡해질 수 있음)
                ax.text(x, y, f"{wafer_id_int}", ha='center', va='center', fontweight="bold", fontsize=6, color='black', zorder=3)

    # PM 상태 텍스트로 표시 (PM1, PM2 옆에 IDLE/PROCESSING)
    for pm_id, pm_state in state["PM_States"].items():
        status = pm_state['status']
        pm_coord = equipment_positions_updated.get(pm_id)
        if pm_coord:
            x, y = pm_coord
            ax.text(x, y - 0.15, status, ha='center', va='top', fontsize=9, color='white' if status == 'PROCESSING' else 'black', fontweight='bold', zorder=3)
            if status == 'PROCESSING':
                # PM 사각형의 색상을 변경하여 처리 중임을 시각적으로 나타냄
                ax.add_patch(plt.Rectangle((x - 0.1, y - 0.1), 0.2, 0.2, color='red', alpha=0.9, zorder=1))
            else:
                ax.add_patch(plt.Rectangle((x - 0.1, y - 0.1), 0.2, 0.2, color='darkblue', alpha=0.7, zorder=1))

    # 현재 시간 텍스트 표시
    ax.text(0.95, 0.02, current_time.strftime('%H:%M:%S'),
            horizontalalignment='right', verticalalignment='bottom',
            transform=ax.transAxes, fontsize=12, color='darkslategray')
    

    return new_wafer_patches # Matplotlib 애니메이션 요구사항에 따라 반환

# --- Main Execution ---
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

    vm_etcher = VMEtcher("LeoWH", N_PM, N_LOT)

    for log_path in LOT_DATA_LOG_PATHs:
        vm_etcher.load_lot_log(log_path)

    # --- 3. 애니메이션을 위한 상태 데이터 추출 ---
    if vm_etcher.min_timestamp and vm_etcher.max_timestamp:
        start_time = vm_etcher.min_timestamp
        # 모든 로그 이벤트를 포함하고, 마지막 이벤트 이후 충분한 시간을 주어 최종 상태를 볼 수 있도록 합니다.
        end_time = vm_etcher.max_timestamp + timedelta(seconds=10) 
        interval_seconds = 1 # 0.5초 간격으로 상태 스냅샷을 찍습니다. 더 부드러운 애니메이션을 위해 짧게 설정

        # 시간에 따른 Etcher 장비의 상태 스냅샷을 가져옵니다.
        etcher_states = vm_etcher.get_state_over_time_interval(start_time, end_time, interval_seconds)
        
        if not etcher_states:
            print("No states collected for animation. Check log file and time range.")
            exit()

        # --- 4. Matplotlib 애니메이션 설정 ---
        fig, ax = plt.subplots(figsize=(10, 10))
        # 초기 정적 요소 그리기 (첫 프레임에만 그리면 됨)
        equipment_positions = setup_plot_elements(ax)
        
        # 웨이퍼 패치를 저장할 리스트 (초기에는 비어있음)
        # FuncAnimation의 `blit=True`를 사용하려면 이 리스트를 `update_animation`이 반환해야 함
        wafer_patches = [] 

        ani = animation.FuncAnimation(
            fig,
            update_animation,
            frames=len(etcher_states),
            fargs=(etcher_states, ax, equipment_positions, wafer_patches),
            interval=interval_seconds * 50, # ms 단위
            repeat=False, # 애니메이션 반복 여부
            # blit=True # blit을 사용하면 더 빠르지만, 모든 요소를 반환해야 하는 복잡성이 있음
                      # 여기서는 간단함을 위해 blit=False로 유지하거나 제거
        )

        save_path = "250626_C607_MPH_Delay.mp4"
        print(save_path)
        ani.save(save_path, writer="ffmpeg", fps=30)
        
        # mp4 파일로 저장하려면 ffmpeg가 설치되어 있어야 합니다.
        # ani.save("etcher_simulation.mp4", writer='ffmpeg', fps=10) # fps는 초당 프레임 수
        
        plt.show()