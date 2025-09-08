import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider

data = np.fromfile("Dots_30_001/Dots_30_001-A1.bin", dtype=np.float32)

fs = 500 
time = np.arange(len(data)) / fs

init_window = 10  

fig, ax = plt.subplots(figsize=(12, 4))
plt.subplots_adjust(bottom=0.35)

line, = ax.plot(time, data, linewidth=0.8)
ax.set_xlabel("Time (s)")
ax.set_ylabel("Amplitude (µV)")
ax.set_title("EEG Channel A1")

ax.set_xlim(0, init_window)

ax_scroll = plt.axes([0.15, 0.2, 0.7, 0.03])
scroll_slider = Slider(ax_scroll, 'Scroll', 0, time[-1] - init_window, valinit=0)

ax_zoom = plt.axes([0.15, 0.1, 0.7, 0.03])
zoom_slider = Slider(ax_zoom, 'Zoom', 1, 60, valinit=init_window) 

def update(val):
    start = scroll_slider.val
    window = zoom_slider.val
    
    if start + window > time[-1]:
        start = time[-1] - window
        scroll_slider.set_val(start)
    ax.set_xlim(start, start + window)
    fig.canvas.draw_idle()

scroll_slider.on_changed(update)
zoom_slider.on_changed(update)

plt.show()
