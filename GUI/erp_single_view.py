import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QCheckBox, QMessageBox
)
from PySide6.QtCore import Qt

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

fs = 1024
pre_stim = 0.2
post_stim = 1.0
vis_conditions = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")
df = pd.read_csv(csv_path)

signal_folder = os.path.join(parent_dir, "Dots_30_001")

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

electrodes = [electrode_to_filename(x) for x in range(128)]
accuracies = [0, 1, 2, 3]

def compute_stimulus_locked_erp(df, signal_file, electrode, visibility,
                                accuracy=1, all_vis=False, pre_stim=0.2, post_stim=1.0, fs=1024):
    data = np.fromfile(signal_file, dtype=np.float32)
    
    if all_vis:
        erp_list = []
        for vis in vis_conditions:
            matching_trials = df[(np.isclose(df["G"], vis)) &
                                 (df["Accuracy"] == accuracy) &
                                 (df["GoodTrialsManual"] == 1)]
            if len(matching_trials) == 0:
                continue
            erp_list.append(_compute_erp_for_trials(data, matching_trials, pre_stim, post_stim, fs))
        if len(erp_list) == 0:
            return None, None, None
        erp_all = np.nanmean(np.stack([x[1] for x in erp_list]), axis=0)
        times = erp_list[0][0]
        erp_std = np.nanstd(np.stack([x[1] for x in erp_list]), axis=0)
        return times, erp_all, erp_std
    else:
        matching_trials = df[(np.isclose(df["G"], visibility)) &
                             (df["Accuracy"] == accuracy) &
                             (df["GoodTrialsManual"] == 1)]
        if len(matching_trials) == 0:
            return None, None, None
        return _compute_erp_for_trials(data, matching_trials, pre_stim, post_stim, fs)

def _compute_erp_for_trials(data, trials_df, pre_stim, post_stim, fs):
    segments = []
    for idx, trial in trials_df.iterrows():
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
    segments_arr = np.stack(segments)
    erp = np.nanmean(segments_arr, axis=0)
    erp_std = np.nanstd(segments_arr, axis=0)
    times = np.linspace(-pre_stim, post_stim, segments_arr.shape[1])
    return times, erp, erp_std

class ERPViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Single Electrode ERP Viewer")
        self.resize(1000, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        controls = QHBoxLayout()
        layout.addLayout(controls)

        controls.addWidget(QLabel("Electrode:"))
        self.electrode_cb = QComboBox()
        self.electrode_cb.addItems(electrodes)
        controls.addWidget(self.electrode_cb)

        controls.addWidget(QLabel("Visibility:"))
        self.visibility_cb = QComboBox()
        self.visibility_cb.addItems([str(v) for v in vis_conditions])
        controls.addWidget(self.visibility_cb)

        self.all_vis_cb = QCheckBox("Average across all visibilities")
        self.all_vis_cb.setChecked(False)
        controls.addWidget(self.all_vis_cb)

        controls.addWidget(QLabel("Accuracy:"))
        self.accuracy_cb = QComboBox()
        self.accuracy_cb.addItems([str(a) for a in accuracies])
        controls.addWidget(self.accuracy_cb)

        self.load_btn = QPushButton("Plot ERP")
        self.load_btn.clicked.connect(self.plot_erp)
        controls.addWidget(self.load_btn)

        self.figure = Figure(figsize=(10, 5))
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        layout.addWidget(self.canvas)

    def plot_erp(self):
        electrode = self.electrode_cb.currentText()
        visibility = float(self.visibility_cb.currentText())
        all_vis = self.all_vis_cb.isChecked()
        accuracy = int(self.accuracy_cb.currentText())

        signal_file = os.path.join(signal_folder, f"Dots_30_001-{electrode}.bin")
        if not os.path.exists(signal_file):
            QMessageBox.critical(self, "Error", f"Signal file for {electrode} not found!")
            return

        result = compute_stimulus_locked_erp(df, signal_file, electrode, visibility,
                                             accuracy=accuracy, all_vis=all_vis,
                                             pre_stim=pre_stim, post_stim=post_stim, fs=fs)
        times, erp, erp_std = result
        if times is None:
            QMessageBox.information(self, "Info", "No trials found for this selection.")
            return

        self.ax.clear()
        self.ax.plot(times, erp*1e6, label="ERP", color="blue")
        self.ax.fill_between(times, (erp-erp_std)*1e6, (erp+erp_std)*1e6, color='gray', alpha=0.3)
        self.ax.axvline(0, color='k', linestyle='--', label="Stimulus onset")
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Amplitude (µV)")
        self.ax.set_title(f"ERP at {electrode}, Visibility {'All' if all_vis else visibility}, Accuracy {accuracy}")
        self.ax.legend()
        self.canvas.draw()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ERPViewer()
    window.show()
    sys.exit(app.exec())
