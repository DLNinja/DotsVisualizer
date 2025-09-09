import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
import os

fs = 1024
signal_file = "Dots_30_001/Dots_30_001-A1.bin"
trials_file = "../trials_combined.csv"

data = np.fromfile(signal_file, dtype=np.float32)
time = np.arange(len(data)) / fs

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")

df = pd.read_csv(csv_path)

def plot_trial(object_number, visibility):
    """
    Plots EEG signal for trials matching given object and visibility.
    Adds scroll + zoom on the time axis.
    """
    matching_trials = df[(df["Stimulus"] == object_number) & (df["G"] == visibility)]

    if matching_trials.empty:
        print("No trials found for object", object_number, "visibility", visibility)
        return

    for idx, trial in matching_trials.iterrows():
        t_fix = trial.get("Fixation", None)   # Fixation
        t_space = trial.get("Space", None) # Space

        if pd.isna(t_fix) or pd.isna(t_space):
            print(f"Skipping trial {idx} (missing timestamps)")
            continue

        start_idx = int(t_fix * fs)
        end_idx = int(t_space * fs)

        sig_segment = data[start_idx:end_idx]
        t_segment = time[start_idx:end_idx]

        # Initial window settings
        window = min(5, t_segment[-1] - t_segment[0])  # start with 5s
        t0 = t_segment[0]

        fig, ax = plt.subplots(figsize=(12, 4))
        plt.subplots_adjust(bottom=0.35)

        line, = ax.plot(t_segment, sig_segment, linewidth=0.8)
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude (µV)")
        ax.set_title(f"Object {object_number}, Visibility {visibility}, Trial {idx}")
        ax.set_xlim(t0, t0 + window)

        # Scroll slider
        ax_scroll = plt.axes([0.1, 0.15, 0.8, 0.03])
        scroll_slider = Slider(ax_scroll, 'Scroll', t_segment[0], t_segment[-1] - window, valinit=t0)

        # Zoom slider
        ax_zoom = plt.axes([0.1, 0.08, 0.8, 0.03])
        zoom_slider = Slider(ax_zoom, 'Zoom', 0.5, (t_segment[-1] - t_segment[0]), valinit=window)

        def update(val):
            new_window = zoom_slider.val
            new_start = scroll_slider.val
            # keep window within range
            if new_start + new_window > t_segment[-1]:
                new_start = t_segment[-1] - new_window
                scroll_slider.set_val(new_start)
            ax.set_xlim(new_start, new_start + new_window)
            fig.canvas.draw_idle()

        scroll_slider.on_changed(update)
        zoom_slider.on_changed(update)

        plt.show()

# Example usage
plot_trial(object_number=29, visibility=0.0)
