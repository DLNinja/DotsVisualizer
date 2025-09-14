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

def compute_stimulus_locked_erp(df, signal_file, visibility, accuracy,
                                pre_stim=0.2, post_stim=1.0, fs=1024):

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
        stim_on = trial["Stimulus_ON"]
        stim_idx = int(stim_on * fs)
        
        start_idx = max(0, stim_idx - int(pre_stim*fs))
        end_idx = min(len(data), stim_idx + int(post_stim*fs))
        
        segment = data[start_idx:end_idx]
        expected_len = int((pre_stim + post_stim) * fs)
        if len(segment) < expected_len:
            segment = np.pad(segment, (0, expected_len - len(segment)), 'nan')
        
        baseline = np.nanmean(segment[:int(pre_stim*fs)])
        segment = segment - baseline
        segments.append(segment)
    
    if not segments:
        return None, None, None
    
    segments_arr = np.stack(segments)
    erp = np.nanmean(segments_arr, axis=0)
    erp_std = np.nanstd(segments_arr, axis=0)
    times = np.linspace(-pre_stim, post_stim, segments_arr.shape[1])
    
    return times, erp, erp_std

def detect_peak(times, erp, component):
    t_min, t_max = component_windows[component]
    idx_window = np.where((times >= t_min) & (times <= t_max))[0]
    if len(idx_window) == 0:
        return None, None
    
    if component.startswith("P"):
        peak_idx = idx_window[np.argmax(erp[idx_window])]
    else:
        peak_idx = idx_window[np.argmin(erp[idx_window])]
    
    latency = times[peak_idx]
    amplitude = erp[peak_idx]
    return latency, amplitude, peak_idx

class ERPComponentViewer(QWidget):
    def __init__(self, csv_path="erp_components_all.csv", component_windows=component_windows):
        super().__init__()
        self.csv_path = csv_path
        self.component_windows = component_windows
        self.df = pd.read_csv(csv_path)
        
        self.setWindowTitle("ERP Component Viewer")
        self.setGeometry(200, 200, 1000, 600)
        
        layout = QHBoxLayout(self)
        
        self.fig, self.ax = plt.subplots(figsize=(6,4))
        self.canvas = FigureCanvas(self.fig)
        layout.addWidget(self.canvas, stretch=3)
        
        right_panel = QVBoxLayout()
        
        # Labels for component info
        self.info_labels = {}
        for comp in self.component_windows.keys():
            lbl = QLabel(f"{comp}: Latency = -- ms, Amplitude = -- µV")
            lbl.setFrameStyle(QFrame.Shape.Panel | QFrame.Shadow.Sunken)
            right_panel.addWidget(lbl)
            self.info_labels[comp] = lbl
        
        # Dropdowns
        self.elec_select = QComboBox()
        self.elec_select.addItems([str(e) for e in sorted(self.df["electrode"].unique())])
        right_panel.addWidget(self.elec_select)
        
        self.vis_select = QComboBox()
        self.vis_select.addItems([str(v) for v in sorted(self.df["visibility"].unique())])
        right_panel.addWidget(self.vis_select)
        
        self.acc_select = QComboBox()
        self.acc_select.addItems([str(a) for a in sorted(self.df["accuracy"].unique())])
        right_panel.addWidget(self.acc_select)

        self.plot_button = QPushButton("Plot ERP")
        self.plot_button.clicked.connect(self.update_plot)
        right_panel.addWidget(self.plot_button)
        
        layout.addLayout(right_panel, stretch=1)
    
    def update_plot(self):
        elec = int(self.elec_select.currentText())
        vis = float(self.vis_select.currentText())
        acc = int(self.acc_select.currentText())
        
        row = self.df[(self.df["electrode"]==elec) &
                      (np.isclose(self.df["visibility"], vis)) &
                      (self.df["accuracy"]==acc)]
        
        if row.empty:
            for comp, lbl in self.info_labels.items():
                lbl.setText(f"{comp}: No data")
            self.ax.clear()
            self.canvas.draw()
            return
        
        row = row.iloc[0]

        signal_file = f"Dots_30_001/Dots_30_001-{electrode_to_filename(elec)}.bin"

        times, erp, erp_std = compute_stimulus_locked_erp(
            df_trials, signal_file, vis, acc, pre_stim, post_stim, fs
        )

        components = ["C1", "P1", "N1", "P2", "N2", "P3"]
        peaks = {}
        for comp in components:
            latency, amp, idx = detect_peak(times, erp, comp)
            peaks[comp] = {"latency": latency, "amplitude": amp, "index": idx}

        self.ax.clear()
        self.ax.axhline(0, color="black", lw=0.8)
        self.ax.axvline(0, color="k", linestyle="--", label="Stimulus onset")
        self.ax.set_title(f"Electrode {elec}, Vis={vis}, Acc={acc}")
        self.ax.set_xlabel("Time (ms)")
        self.ax.set_ylabel("Amplitude (µV)")

        if erp is not None:
            self.ax.plot(times*1000, erp*1e6, label="ERP", color="blue")   # ERP line
            self.ax.fill_between(times*1000, (erp-erp_std)*1e6, (erp+erp_std)*1e6,
                                color="gray", alpha=0.3)
        
        for comp in components:
            lat = row[f"{comp}_lat_ms"]
            amp = row[f"{comp}_amp_uV"]
            idx = peaks[comp]["index"]
            if not np.isnan(lat) and not np.isnan(amp):
                self.ax.plot(times[idx]*1000, erp[idx]*1e6, 'o', label=f"{comp} ({peaks[comp]['latency']*1000:.0f} ms)")
                self.info_labels[comp].setText(f"{comp}: Lat {lat:.1f} ms, Amp {amp:.2f} µV")
            else:
                self.info_labels[comp].setText(f"{comp}: No peak detected")
        
        self.ax.legend()
        self.canvas.draw()