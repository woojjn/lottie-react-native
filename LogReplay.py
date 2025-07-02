import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import matplotlib.animation as animation
from datetime import datetime
from matplotlib.widgets import Slider
from matplotlib.widgets import Button
import os

# --- Configuration Constants ---
N_WAFER = 25
PM_NAMES = ["PM1", "PM2", "PM3", "PM4", "PM5"]
N_PM = len(PM_NAMES)
WAFER_LOG_PATH = r"C:\Users\wjgo\Desktop\EasyCluster\06.25 M14 Leo WH MPH 관련 반출요청\06.25_B305 MPH 관련\Scheduler\Lot Log\094441\WaferData.log"

# Wafer Color Definitions
COLOR_WAFER_NORMAL = "#118dee"  # Blue
COLOR_WAFER_PROCESSING = "green"
COLOR_WAFER_COMPLETED = "#ee6d10"  # Orange (used when wafer workflow is finished)

# Wafer Marker Size Definitions
MARKER_SIZE_SMALL = 15  # For wafers in LOT
MARKER_SIZE_LARGE = 30  # For wafers at equipment

# --- Helper Functions ---
def time_to_stamp(time_str):
    """Converts a 'HH:MM:SS' string to seconds."""
    h, m, s = map(int, time_str.split(":"))
    return h * 3600 + m * 60 + s

def date_to_time(date_str, time_str):
    """Converts 'YYYY/MM/DD' and 'HH:MM:SS' strings to a Unix timestamp."""
    y, month, d = map(int, date_str.split("/"))
    h, m, s = map(int, time_str.split(":"))
    return int(datetime(y, month, d, h, m, s).timestamp())

def time_to_real_time(time_in_seconds, first_timestamp_s):
    """Converts relative time (seconds from first_timestamp_s) back to HH:MM:SS format."""
    real_timestamp = time_in_seconds + first_timestamp_s
    dt_object = datetime.fromtimestamp(real_timestamp)
    return f"{dt_object.hour:02}:{dt_object.minute:02}:{dt_object.second:02}"


# --- Data Loading and Preprocessing ---
def load_animation_data(log_path):
    """
    Loads wafer log data, processes it, and generates frame-by-frame states
    for wafers and PMs suitable for animation.

    Args:
        log_path (str): Path to the WaferData.log file.

    Returns:
        tuple: (wafers_per_frame, pms_per_frame, frame_length, first_global_timestamp)
            - wafers_per_frame (list[list[dict]]): State of each wafer at each frame.
            - pms_per_frame (dict[str, list[tuple]]): State of each PM at each frame.
            - frame_length (int): Total number of frames for the animation.
            - first_global_timestamp (int): Unix timestamp of the very first event.
    """
    all_wafer_events = []
    first_global_timestamp = None
    max_time_relative = 0
    # Tracks the end time of the *last* PROCESS event for each wafer to determine workflow completion
    wafer_last_process_end_time = [-1] * N_WAFER

    with open(log_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    for line in lines:
        if line.strip() == "" or line.startswith("METHOD"):
            continue

        parts = line.split(maxsplit=7)
        if len(parts) < 8:
            continue

        wafer_idx = int(parts[0]) - 1  # Convert to 0-indexed
        location_raw = parts[1].replace("$", "")
        start_t_stamp = date_to_time(parts[2], parts[3])
        end_t_stamp = date_to_time(parts[4], parts[5])
        elapsed_sec = time_to_stamp(parts[6])
        task_raw = parts[7]

        if first_global_timestamp is None:
            first_global_timestamp = start_t_stamp

        start_t_relative = start_t_stamp - first_global_timestamp
        end_t_relative = end_t_stamp - first_global_timestamp

        task_type = "WAIT"
        if "GET" in task_raw:
            task_type = "GET"
        elif "PUT" in task_raw:
            task_type = "PUT"
        elif "Main_Recipe" in task_raw:
            task_type = "PROCESS"

        all_wafer_events.append({
            'wafer_idx': wafer_idx,
            'start_time': start_t_relative,
            'end_time': end_t_relative,
            'location': location_raw,
            'task': task_type,
            'elapsed_processing_time': elapsed_sec
        })

        max_time_relative = max(max_time_relative, end_t_relative)

        if task_type == "PROCESS":
            wafer_last_process_end_time[wafer_idx] = max(wafer_last_process_end_time[wafer_idx], end_t_relative)

    # Add a buffer to the animation length
    frame_length = max_time_relative + 10

    # Initialize wafer states for all frames
    # wafers_per_frame[frame_idx][wafer_idx] = {location, task, is_workflow_finished}
    wafers_per_frame = [[{
        'location': f"LOT{i+1}",
        'task': "WAIT",
        'is_workflow_finished': False
    } for i in range(N_WAFER)] for _ in range(frame_length)]

    # Initialize PM states for all frames
    # pms_per_frame[pm_name][frame_idx] = (current_process_time, total_expected_process_time)
    pms_per_frame = {pm_name: [(0, 0) for _ in range(frame_length)] for pm_name in PM_NAMES}

    # Track the last known state of each wafer to fill gaps (pre-event states)
    last_known_wafer_location = [f"LOT{i+1}" for i in range(N_WAFER)]
    last_event_end_time_for_wafer = [-1] * N_WAFER

    # Sort events by wafer_idx then by start_time to ensure sequential processing per wafer
    all_wafer_events.sort(key=lambda x: (x['wafer_idx'], x['start_time']))

    for event in all_wafer_events:
        wafer_idx = event['wafer_idx']
        start_t = event['start_time']
        end_t = event['end_time']
        location = event['location']
        task = event['task']
        elapsed_proc_time = event['elapsed_processing_time']

        # Fill the gap (if any) between the previous event's end and the current event's start
        for t in range(last_event_end_time_for_wafer[wafer_idx] + 1, min(start_t, frame_length)):
            if t >= 0:
                wafers_per_frame[t][wafer_idx]['location'] = last_known_wafer_location[wafer_idx]
                wafers_per_frame[t][wafer_idx]['task'] = "WAIT"
                wafers_per_frame[t][wafer_idx]['is_workflow_finished'] = \
                    (wafer_last_process_end_time[wafer_idx] != -1 and t >= wafer_last_process_end_time[wafer_idx])

        # Fill frames for the current event's duration
        for t in range(start_t, min(end_t, frame_length)):
            wafers_per_frame[t][wafer_idx]['location'] = location
            wafers_per_frame[t][wafer_idx]['task'] = task
            wafers_per_frame[t][wafer_idx]['is_workflow_finished'] = \
                (wafer_last_process_end_time[wafer_idx] != -1 and t >= wafer_last_process_end_time[wafer_idx])

            if task == "PROCESS" and location in PM_NAMES:
                pms_per_frame[location][t] = (t - start_t, elapsed_proc_time)

        # Update last known state for this wafer after this event
        last_known_wafer_location[wafer_idx] = location
        last_event_end_time_for_wafer[wafer_idx] = end_t - 1

    # After all events, fill any remaining frames for wafers that are done or waiting
    for wafer_idx in range(N_WAFER):
        for t in range(last_event_end_time_for_wafer[wafer_idx] + 1, frame_length):
            if t >= 0:
                # wafers_per_frame[t][wafer_idx]['location'] = last_known_wafer_location[wafer_idx]
                wafers_per_frame[t][wafer_idx]['task'] = "WAIT"
                wafers_per_frame[t][wafer_idx]['is_workflow_finished'] = \
                    (wafer_last_process_end_time[wafer_idx] != -1 and t >= wafer_last_process_end_time[wafer_idx])

    return wafers_per_frame, pms_per_frame, frame_length, first_global_timestamp

# --- Plotting Setup ---
def setup_plot_elements(ax):
    """
    Sets up the static elements of the plot (equipment locations, labels).

    Args:
        ax (matplotlib.axes.Axes): The axes object to draw on.

    Returns:
        dict: A dictionary mapping equipment names to their (x, y) coordinates.
    """
    rad = np.deg2rad(360 / (N_PM + 1))

    # Define equipment positions
    equipment_positions = {
        "BM1": ([-0.3], [-1]),
        "BM2": ([0.3], [-1]),
        "VTM": ([0], [0]),
        "LOT": ([0], [-2]),
    }
    for i in range(1, N_PM + 1):
        equipment_positions[f"PM{i}"] = [-np.sin(rad * i)], [-np.cos(rad * i)]

    # Define individual LOT positions for each wafer
    for i in range(N_WAFER):
        x_offset, y_offset = i % 5, i // 5
        x_coord = -0.2 + 0.1 * x_offset
        y_coord = -2.2 + 0.1 * y_offset
        equipment_positions[f"LOT{i + 1}"] = ([x_coord], [y_coord])

    # Plot static equipment locations and labels
    for name, (x, y) in equipment_positions.items():
        x_coord, y_coord = x[0], y[0]
        if name == "LOT":
            ax.text(x_coord, y_coord + 0.35, name, ha='center', fontsize=20, fontweight="bold")
            ax.fill_between([-0.3, 0.3], [-2.3, -2.3], [-1.7, -1.7], color="black", alpha=0.5)
        elif name.startswith("LOT"):
            pass
        else: # BM, VTM, PMs
            ax.text(x_coord, y_coord + 0.3, name, ha='center', fontsize=20, fontweight="bold")
            ax.plot(x_coord, y_coord, 'ks', markersize=40)  # Equipment marker: black square

    return equipment_positions

# --- Main Animation Logic ---
def main():
    # Set Matplotlib font for Korean characters
    plt.rc('font', family="Malgun Gothic")
    plt.rcParams['axes.unicode_minus'] = False

    # Load and preprocess animation data
    wafers_per_frame, pms_per_frame, frame_length, first_global_timestamp = load_animation_data(WAFER_LOG_PATH)

    # Setup the plot
    fig, ax = plt.subplots(figsize=(10, 15))
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-2.5, 1.6)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])

    global EQUIPMENT_POSITIONS
    EQUIPMENT_POSITIONS = setup_plot_elements(ax)

    # Initialize animated elements (global references for FuncAnimation)
    global WAFER_DOTS, WAFER_TEXTS, PROCESS_TEXTS, TIME_TEXT





    WAFER_DOTS = [ax.plot([], [], color=COLOR_WAFER_NORMAL, marker="o", markersize=MARKER_SIZE_LARGE, markeredgecolor="black")[0] for _ in range(N_WAFER)]
    WAFER_TEXTS = [
        ax.text(
            EQUIPMENT_POSITIONS[wafers_per_frame[0][i]['location']][0][0],
            EQUIPMENT_POSITIONS[wafers_per_frame[0][i]['location']][1][0],
            f'{i+1}',
            fontsize=11, fontweight="bold", c="white", ha='center', va='center'
        ) for i in range(N_WAFER)
    ]
    PROCESS_TEXTS = [ax.text(EQUIPMENT_POSITIONS[pm][0][0], EQUIPMENT_POSITIONS[pm][1][0] + 0.15, f'0',
                              fontsize=12, fontweight="bold", c="red", ha='center', va='center')
                     for pm in PM_NAMES]
    TIME_TEXT = ax.text(0, 1.5, '', fontsize=15, fontweight="bold", ha='center')

    def init_animation_elements():
        """Initializes the animated plot elements for blitting."""
        for wafer_dot in WAFER_DOTS:
            wafer_dot.set_data([], [])
            wafer_dot.set_markersize(MARKER_SIZE_SMALL) # Default initial size

        for i, wafer_text in enumerate(WAFER_TEXTS):
            initial_state = wafers_per_frame[0][i]
            x, y = EQUIPMENT_POSITIONS[initial_state['location']]
            wafer_text.set_position([x[0], y[0]])

        for process_text in PROCESS_TEXTS:
            process_text.set_text("0")

        TIME_TEXT.set_text('')

        return WAFER_DOTS + WAFER_TEXTS + PROCESS_TEXTS + [TIME_TEXT]

    def update_animation_frame(frame_idx):
        """Updates the position and status of wafers and PMs for each frame."""
        for i in range(N_WAFER):
            wafer_data = wafers_per_frame[frame_idx][i]
            location = wafer_data['location']
            task = wafer_data['task']
            is_workflow_finished = wafer_data['is_workflow_finished']

            x_coords, y_coords = EQUIPMENT_POSITIONS[location]
            wafer_dot = WAFER_DOTS[i]
            wafer_text = WAFER_TEXTS[i]

            # Set wafer color based on its state
            if is_workflow_finished:
                wafer_dot.set_markerfacecolor(COLOR_WAFER_COMPLETED)
            elif task == "PROCESS":
                wafer_dot.set_markerfacecolor(COLOR_WAFER_PROCESSING)
            else:
                wafer_dot.set_markerfacecolor(COLOR_WAFER_NORMAL)

            # Set wafer marker size
            if location.startswith("LOT"):
                wafer_dot.set_markersize(MARKER_SIZE_SMALL)
            else:
                wafer_dot.set_markersize(MARKER_SIZE_LARGE)

            # Update wafer position and text position
            wafer_dot.set_data(x_coords, y_coords)
            wafer_text.set_position([x_coords[0], y_coords[0]])

        # Update PM process times
        for i, pm_name in enumerate(PM_NAMES):
            current_time_in_pm, total_expected_time = pms_per_frame[pm_name][frame_idx]
            PROCESS_TEXTS[i].set_text(f"{current_time_in_pm}/{total_expected_time}")

        # Update global time text
        current_real_time = time_to_real_time(frame_idx, first_global_timestamp)
        total_real_time = time_to_real_time(frame_length -1, first_global_timestamp) # Use frame_length-1 for actual end time
        progress_percent = (frame_idx / (frame_length -1)) * 100 if (frame_length -1) > 0 else 0
        TIME_TEXT.set_text(f"{current_real_time}/{total_real_time} ({progress_percent:.1f}%)")

        return WAFER_DOTS + WAFER_TEXTS + PROCESS_TEXTS + [TIME_TEXT]
    
    ax_button = plt.axes([0.4, 0.05, 0.2, 0.075])  # [left, bottom, width, height]
    save_button = Button(ax_button, '저장 (mp4)', hovercolor='0.975')

    # Create the animation
    ani = FuncAnimation(fig, update_animation_frame, frames=frame_length, init_func=init_animation_elements,
                        interval=50, blit=True, repeat=False)
                        
    def save_animation(event):
        # FFwriter = animation.FFMpegWriter()
        print(animation.writers.list())
        print("애니메이션 저장 중...")
        wafer_time_path = os.path.split(os.path.split(WAFER_LOG_PATH)[0])[-1]

        save_path = wafer_time_path + ".mp4"
        print(save_path)
        ani.save(save_path, writer="ffmpeg", fps=30)
        print(f"저장 완료: {save_path}")

    save_button.on_clicked(save_animation)

    plt.title("웨이퍼 위치 이동 시각화")
    plt.show()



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
    main()