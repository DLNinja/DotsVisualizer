import sys
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QSlider, QMessageBox
)
from PySide6.QtCore import Qt

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

fs = 1024
trials_file = "../trials_combined.csv"

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")
df = pd.read_csv(csv_path)

brain_zones = {
    "occipital": [12,13,14,15,16,20,21,22,23,24,25,26,27,28,29],
    "frontal": [76,77,78,79,80,81,82,83,89,90,91,92],
    "parietal": [0,1,32,33,51,64,65,74,86,87,96,97,110,111],
    "left temporal": [103,104,105,116,117,118,119,120,121,125,126,127],
    "right temporal": [41,42,43,45,46,47,55,56,57,58,59,60],
}


class EEGViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EEG Signal Viewer")
        self.resize(1000, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        controls = QHBoxLayout()

        controls.addWidget(QLabel("Stimulus:"))
        self.object_cb = QComboBox()
        self.object_cb.addItems([str(i) for i in range(1, 31)])
        controls.addWidget(self.object_cb)

        controls.addWidget(QLabel("Visibility:"))
        self.vis_cb = QComboBox()
        self.vis_cb.addItems([str(v) for v in [0.0,0.05,0.10,0.15,0.20,0.25,0.30]])
        controls.addWidget(self.vis_cb)

        load_btn = QPushButton("Load Trial")
        load_btn.clicked.connect(self.load_trial)
        controls.addWidget(load_btn)

        controls.addWidget(QLabel("File Letter:"))
        self.letter_cb = QComboBox()
        self.letter_cb.addItems(list("ABCD"))
        controls.addWidget(self.letter_cb)

        controls.addWidget(QLabel("File Number:"))
        self.number_cb = QComboBox()
        self.number_cb.addItems([str(i) for i in range(1, 33)])
        controls.addWidget(self.number_cb)

        main_layout.addLayout(controls)

        self.figure = Figure(figsize=(10, 4))
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        main_layout.addWidget(self.canvas)

        sliders = QHBoxLayout()

        sliders.addWidget(QLabel("Scroll:"))
        self.scroll_slider = QSlider(Qt.Horizontal)
        self.scroll_slider.setMinimum(0)
        self.scroll_slider.valueChanged.connect(self.update_plot)
        sliders.addWidget(self.scroll_slider)

        sliders.addWidget(QLabel("Zoom:"))
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setMinimum(500)
        self.zoom_slider.setMaximum(5000)
        self.zoom_slider.setValue(5000)
        self.zoom_slider.valueChanged.connect(self.update_plot)
        sliders.addWidget(self.zoom_slider)

        main_layout.addLayout(sliders)

        self.t_segment = None
        self.sig_segment = None
        self.t0 = 0
        self.window = 5
        self.data = None

    def load_trial(self):
        file_name = f"{self.letter_cb.currentText()}{self.number_cb.currentText()}"
        file_path = f"Dots_30_001/Dots_30_001-{file_name}.bin"

        if not os.path.exists(file_path):
            QMessageBox.critical(self, "Error", f"File {file_path} not found!")
            return

        self.data = np.fromfile(file_path, dtype=np.float32)
        time = np.arange(len(self.data)) / fs

        obj = int(self.object_cb.currentText())
        vis = float(self.vis_cb.currentText())
        matching_trials = df[(df["Stimulus"] == obj) & (np.isclose(df["G"], vis))]

        if matching_trials.empty:
            QMessageBox.information(self, "Info", f"No trials found for stimulus {obj}, visibility {vis}")
            return

        trial = matching_trials.iloc[0]
        t_fix = trial.get("Fixation", None)
        t_space = trial.get("Space", None)
        if pd.isna(t_fix) or pd.isna(t_space):
            QMessageBox.information(self, "Info", "Trial missing timestamps")
            return

        start_idx = int(t_fix * fs)
        end_idx = int(t_space * fs)

        self.sig_segment = self.data[start_idx:end_idx]
        self.t_segment = time[start_idx:end_idx]
        self.t0 = self.t_segment[0]
        self.window = min(5, self.t_segment[-1] - self.t_segment[0])

        # Update sliders
        self.zoom_slider.setMaximum(int((self.t_segment[-1]-self.t_segment[0])*1000))
        self.zoom_slider.setValue(int(self.window*1000))

        self.scroll_slider.setMaximum(int((self.t_segment[-1] - self.t_segment[0]) * 1000))
        self.scroll_slider.setValue(0)

        self.update_plot()

    def update_plot(self):
        if self.t_segment is None or self.sig_segment is None:
            return

        start = self.scroll_slider.value() / 1000
        win = self.zoom_slider.value() / 1000

        t_plot = self.t_segment - self.t_segment[0]
        start_rel = start

        if start_rel + win > t_plot[-1]:
            start_rel = t_plot[-1] - win
            self.scroll_slider.setValue(int(start_rel * 1000))

        self.ax.clear()
        self.ax.plot(t_plot, self.sig_segment, linewidth=0.8)
        self.ax.set_xlim(start_rel, start_rel + win)
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Amplitude (µV)")
        self.ax.set_title(f"Stimulus {self.object_cb.currentText()}, Visibility {self.vis_cb.currentText()}")
        self.canvas.draw()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = EEGViewer()
    win.show()
    sys.exit(app.exec())
