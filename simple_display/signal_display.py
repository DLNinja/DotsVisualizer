import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import os

# Parameters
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


class EEGViewer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EEG Signal Viewer")
        self.geometry("1000x600")

        # Controls frame
        control_frame = tk.Frame(self)
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        tk.Label(control_frame, text="Stimulus:").pack(side=tk.LEFT)
        self.object_var = tk.IntVar(value=1)
        self.object_cb = ttk.Combobox(control_frame, textvariable=self.object_var, width=5, state="readonly")
        self.object_cb['values'] = list(range(1, 31))
        self.object_cb.pack(side=tk.LEFT, padx=5)

        tk.Label(control_frame, text="Visibility:").pack(side=tk.LEFT)
        self.vis_var = tk.DoubleVar(value=0.0)
        self.vis_cb = ttk.Combobox(control_frame, textvariable=self.vis_var, width=5, state="readonly")
        self.vis_cb['values'] = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
        self.vis_cb.pack(side=tk.LEFT, padx=5)

        tk.Button(control_frame, text="Load Trial", command=self.load_trial).pack(side=tk.LEFT, padx=5)

        # File selector using two comboboxes
        tk.Label(control_frame, text="File Letter:").pack(side=tk.LEFT)
        self.letter_var = tk.StringVar()
        self.letter_cb = ttk.Combobox(control_frame, textvariable=self.letter_var, width=3, state="readonly")
        self.letter_cb['values'] = list("ABCD")
        self.letter_cb.current(0)
        self.letter_cb.pack(side=tk.LEFT, padx=2)

        tk.Label(control_frame, text="File Number:").pack(side=tk.LEFT)
        self.number_var = tk.IntVar()
        self.number_cb = ttk.Combobox(control_frame, textvariable=self.number_var, width=4, state="readonly")
        self.number_cb['values'] = list(range(1, 33))
        self.number_cb.current(0)
        self.number_cb.pack(side=tk.LEFT, padx=2)

        # Matplotlib figure
        self.fig, self.ax = plt.subplots(figsize=(10, 4))
        plt.subplots_adjust(bottom=0.2)
        self.line, = self.ax.plot([], [], linewidth=0.8)
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Amplitude (µV)")

        # Canvas for Tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Scroll and Zoom sliders
        slider_frame = tk.Frame(self)
        slider_frame.pack(side=tk.BOTTOM, fill=tk.X)

        tk.Label(slider_frame, text="Scroll:").pack(side=tk.LEFT)
        self.scroll_slider = tk.Scale(slider_frame, from_=0, to=1, orient=tk.HORIZONTAL,
                                    length=400, command=self.update_plot)
        self.scroll_slider.pack(side=tk.LEFT, padx=5)

        tk.Label(slider_frame, text="Zoom:").pack(side=tk.LEFT)
        self.zoom_slider = tk.Scale(slider_frame, from_=500, to=5000, orient=tk.HORIZONTAL,
                                    length=200, command=self.update_plot)
        self.zoom_slider.set(5)
        self.zoom_slider.pack(side=tk.LEFT, padx=5)

        # Store current segment
        self.t_segment = None
        self.sig_segment = None
        self.t0 = 0
        self.window = 5
        self.data = None


    def load_trial(self):
        # Combine letter and number to get file name
        file_name = f"{self.letter_var.get()}{self.number_var.get()}"
        file_path = f"Dots_30_001/Dots_30_001-{file_name}.bin"

        if not os.path.exists(file_path):
            messagebox.showerror("Error", f"File {file_path} not found!")
            return

        self.data = np.fromfile(file_path, dtype=np.float32)
        time = np.arange(len(self.data)) / fs

        obj = int(self.object_var.get())
        vis = float(self.vis_var.get())
        matching_trials = df[(df["Stimulus"] == obj) & (np.isclose(df["G"], vis))]

        if matching_trials.empty:
            messagebox.showinfo("Info", f"No trials found for stimulus {obj}, visibility {vis}")
            return

        # Take first matching trial
        trial = matching_trials.iloc[0]
        t_fix = trial.get("Fixation", None)
        t_space = trial.get("Space", None)
        if pd.isna(t_fix) or pd.isna(t_space):
            messagebox.showinfo("Info", "Trial missing timestamps")
            return

        start_idx = int(t_fix * fs)
        end_idx = int(t_space * fs)

        self.sig_segment = self.data[start_idx:end_idx]
        self.t_segment = time[start_idx:end_idx]
        self.t0 = self.t_segment[0]
        self.window = min(5, self.t_segment[-1] - self.t_segment[0])

        #self.scroll_slider.config(from_=int(self.t_segment[0]*1000),
        #                  to=int((self.t_segment[-1]-self.window)*1000))
        self.zoom_slider.config(from_=500,
                                to=int((self.t_segment[-1]-self.t_segment[0])*1000))
        #self.scroll_slider.set(int(self.t0*1000))
        self.zoom_slider.set(int(self.window*1000))

        # Scroll slider values should also be relative to 0
        self.scroll_slider.config(from_=0,
                                to=int((self.t_segment[-1] - self.t_segment[0]) * 1000))
        self.scroll_slider.set(0)

        self.update_plot(None)

    def update_plot(self, val):
        if self.t_segment is None or self.sig_segment is None:
            return

        start = self.scroll_slider.get() / 1000
        win = self.zoom_slider.get() / 1000

        t_plot = self.t_segment - self.t_segment[0]
        start_rel = start

        if start_rel + win > t_plot[-1]:
            start_rel = t_plot[-1] - win
            self.scroll_slider.set(int(start_rel * 1000)) 

        self.ax.clear()
        self.ax.plot(t_plot, self.sig_segment, linewidth=0.8)
        
        self.ax.set_xlim(start_rel, start_rel + win)
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Amplitude (µV)")
        self.ax.set_title(f"Stimulus {int(self.object_var.get())}, Visibility {float(self.vis_var.get())}")
        self.canvas.draw()

if __name__ == "__main__":
    app = EEGViewer()
    app.mainloop()
