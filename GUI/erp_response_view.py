import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QScrollArea, QFrame
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

fs = 1024
pre_stim = 0.2
post_stim = 1.0

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")
df_trials = pd.read_csv(csv_path)

component_windows = {
    "C1": (0.05, 0.07),
    "P1": (0.08, 0.12),
    "N1": (0.13, 0.18),
    "P2": (0.18, 0.25),
    "N2": (0.25, 0.35),
    "P3": (0.30, 0.50)
}

brain_zones = {
    "occipital": [12,13,14,15,16,20,21,22,23,24,25,26,27,28,29],
    "frontal": [76,77,78,79,80,81,82,83,89,90,91,92],
    "parietal": [0,1,32,33,51,64,65,74,86,87,96,97,110,111],
    "left temporal": [103,104,105,116,117,118,119,120,121,125,126,127],
    "right temporal": [41,42,43,45,46,47,55,56,57,58,59,60],
}

def electrode_to_filename(elec_idx):
    if 0 <= elec_idx < 32:
        return f"A{elec_idx+1}"
    elif 32 <= elec_idx < 64:
        return f"B{elec_idx-31}"
    elif 64 <= elec_idx < 96:
        return f"C{elec_idx-63}"
    elif 96 <= elec_idx < 128:
        return f"D{elec_idx-95}"
    else:
        raise ValueError("Electrode index out of range 0-127")

def compute_keypress_locked_erp(df, signal_file, visibility, accuracy,
                                pre_key=1.0, post_key=0.0, baseline_pre_stim=0.2,
                                fs=1024):
    if not os.path.exists(signal_file):
        return None, None, None

    data = np.fromfile(signal_file, dtype=np.float32)

    matching_trials = df[(np.isclose(df["G"], visibility)) &
                         (df["Accuracy"] == accuracy) &
                         (df["GoodTrialsManual"] == 1)]
    
    if matching_trials.empty:
        return None, None, None

    segments = []
    for _, trial in matching_trials.iterrows():
        keypress_times = [trial.get(col, np.nan) for col in ["Keypress_A", "Keypress_S", "Keypress_L"]]
        keypress_times = [t for t in keypress_times if not np.isnan(t)]
        if not keypress_times:
            continue
        keypress_on = keypress_times[0]

        key_idx = int(keypress_on * fs)
        start_idx = max(0, key_idx - int(pre_key*fs))
        end_idx = min(len(data), key_idx + int(post_key*fs))
        segment = data[start_idx:end_idx]

        stim_on = trial["Stimulus_ON"]
        stim_idx = int(stim_on * fs)
        baseline_idx = slice(max(0, stim_idx - int(baseline_pre_stim*fs)), stim_idx)
        baseline = np.nanmean(data[baseline_idx])
        segment = segment - baseline

        expected_len = int((pre_key + post_key) * fs)
        if len(segment) < expected_len:
            segment = np.pad(segment, (0, expected_len - len(segment)), 'nan')
        
        segments.append(segment)

    if not segments:
        return None, None, None

    segments_arr = np.stack(segments)
    erp = np.nanmean(segments_arr, axis=0)
    erp_std = np.nanstd(segments_arr, axis=0)
    times = np.linspace(-pre_key, post_key, segments_arr.shape[1])
    
    return times, erp, erp_std


def detect_peak(times, erp, component):
    t_min, t_max = component_windows[component]
    idx_window = np.where((times >= t_min) & (times <= t_max))[0]
    if len(idx_window) == 0:
        return None, None, None
    
    if component.startswith("P"):
        peak_idx = idx_window[np.argmax(erp[idx_window])]
    else:
        peak_idx = idx_window[np.argmin(erp[idx_window])]
    
    latency = times[peak_idx]
    amplitude = erp[peak_idx]
    return latency, amplitude, peak_idx

class ERPResponseWindow(QWidget):
    def __init__(self, component_windows=component_windows):
        super().__init__()
        self.component_windows = component_windows
        self.show_components = True 
        
        self.setWindowTitle("Zone ERP Viewer")
        self.setGeometry(200, 200, 1000, 600)
        
        layout = QHBoxLayout(self)
        
        self.fig, self.ax = plt.subplots(figsize=(6,4))
        self.canvas = FigureCanvas(self.fig)
        layout.addWidget(self.canvas, stretch=3)
        
        right_panel = QVBoxLayout()
        
        # Zone selector
        self.zone_select = QComboBox()
        self.zone_select.addItems(list(brain_zones.keys()))
        right_panel.addWidget(QLabel("Brain zone:"))
        right_panel.addWidget(self.zone_select)
        
        # Visibility selector
        self.vis_select = QComboBox()
        self.vis_select.addItems([str(v) for v in sorted(df_trials["G"].unique())])
        right_panel.addWidget(QLabel("Visibility:"))
        right_panel.addWidget(self.vis_select)
        
        # Accuracy selector
        self.acc_select = QComboBox()
        self.acc_select.addItems([str(a) for a in sorted(df_trials["Accuracy"].unique())])
        right_panel.addWidget(QLabel("Accuracy:"))
        right_panel.addWidget(self.acc_select)
        
        # Plot button
        self.plot_button = QPushButton("Plot Zone ERP")
        self.plot_button.clicked.connect(self.update_plot)
        right_panel.addWidget(self.plot_button)
        
        layout.addLayout(right_panel, stretch=1)
    
    def toggle_components(self):
        self.show_components = not self.show_components
        self.update_plot()
    
    def update_plot(self):
        zone = self.zone_select.currentText()
        vis = float(self.vis_select.currentText())
        acc = int(self.acc_select.currentText())

        erps = []
        times_arr = []

        for elec in brain_zones[zone]:
            signal_file = f"Dots_30_001/Dots_30_001-{electrode_to_filename(elec)}.bin"
            if not os.path.exists(signal_file):
                continue

            data = np.fromfile(signal_file, dtype=np.float32)
            segments = []

            for _, trial in df_trials[(np.isclose(df_trials["G"], vis)) &
                                    (df_trials["Accuracy"]==acc) &
                                    (df_trials["GoodTrialsManual"]==1)].iterrows():
                keypress_times = [trial.get(col, np.nan) for col in ["Keypress_A", "Keypress_S", "Keypress_L"]]
                keypress_times = [t for t in keypress_times if not np.isnan(t)]
                if not keypress_times:
                    continue
                key_on = keypress_times[0]

                key_idx = int(key_on * fs)
                start_idx = max(0, key_idx - int(1.0 * fs))
                end_idx = key_idx
                segment = data[start_idx:end_idx]

                stim_on = trial["Stimulus_ON"]
                stim_idx = int(stim_on * fs)
                baseline_idx = slice(max(0, stim_idx - int(0.2 * fs)), stim_idx)
                baseline = np.nanmean(data[baseline_idx])
                segment = segment - baseline

                segments.append(segment)

            if not segments:
                continue

            segments_arr = np.vstack(segments)
            erp = np.nanmean(segments_arr, axis=0)
            erps.append(erp)
            times_arr.append(np.linspace(-1.0, 0, segments_arr.shape[1]))

        if not erps:
            self.ax.clear()
            self.ax.set_title(f"No ERP data for zone {zone}, Vis={vis}, Acc={acc}")
            self.canvas.draw()
            return

        erps_arr = np.vstack(erps)
        avg_erp = np.nanmean(erps_arr, axis=0)
        avg_std = np.nanstd(erps_arr, axis=0)
        times = times_arr[0]

        components = list(self.component_windows.keys())
        peaks = {}
        for comp in components:
            latency, amp, idx = detect_peak(times, avg_erp, comp)
            peaks[comp] = {"latency": latency, "amplitude": amp, "index": idx}

        self.ax.clear()
        self.ax.axhline(0, color="black", lw=0.8)
        self.ax.axvline(0, color="k", linestyle="--", label="Keypress")
        self.ax.set_title(f"Zone {zone}, Vis={vis}, Acc={acc}")
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Amplitude (µV)")
        self.ax.plot(times, avg_erp*1e6, label="Avg ERP", color="blue")
        self.ax.fill_between(times, (avg_erp-avg_std)*1e6, (avg_erp+avg_std)*1e6,
                            color="gray", alpha=0.3)

        self.ax.legend()
        self.canvas.draw()




