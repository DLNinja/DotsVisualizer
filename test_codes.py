import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
import os

fs = 1024  

eeg_path = "Dots_30_001/Dots_30_001-A1.bin"   # change to your channel file if needed
codes_path = "Dots_30_001/Dots_30_001-Event-Codes.bin"
ts_path = "Dots_30_001/Dots_30_001-Event-Timestamps.bin"

# --- Load events (correct dtype) ---
codes = np.fromfile(codes_path, dtype='<i4')
samples = np.fromfile(ts_path, dtype='<i4')
times = samples / fs

labels = {
    250: "Start experiment", 251: "Start block", 128: "Fixation dot (red)",
    150: "End fixation / blank", 129: "Stimulus ON",
    1: "Keypress L (certain)", 2: "Keypress S (uncertain)", 3: "Keypress A (nothing)",
    131: "Message verbal response", 132: "Space pressed to continue",
    252: "End block", 255: "End experiment"
}

# --- Try to load EEG (if present) ---
if os.path.exists(eeg_path):
    eeg = np.fromfile(eeg_path, dtype=np.float32)
    time_axis = np.arange(len(eeg)) / fs
else:
    eeg = None
    time_axis = None
    print("EEG file not found at", eeg_path, "- plotting events-only timeline instead.")

# --- Create figure ---
fig, ax = plt.subplots(figsize=(12,4))
plt.subplots_adjust(bottom=0.30)

if eeg is not None:
    line, = ax.plot(time_axis, eeg, linewidth=0.6)
    ax.set_ylim(np.min(eeg)*1.1, np.max(eeg)*1.1)
else:
    ax.set_ylim(-1, 2)
    line = None

ax.set_xlabel("Time (s)")
ax.set_title("EEG with event markers" if eeg is not None else "Event timeline")

init_window = 10.0
ax.set_xlim(0, init_window)

# slider axes
ax_scroll = plt.axes([0.12, 0.18, 0.76, 0.04])
scroll_slider = Slider(ax_scroll, 'Scroll', 0.0, max(times[-1] - init_window, 0.0), valinit=0.0)

ax_zoom = plt.axes([0.12, 0.10, 0.76, 0.04])
zoom_slider = Slider(ax_zoom, 'Window (s)', 0.5, max(60.0, init_window), valinit=init_window)

# store event artist handles to remove/update
event_artists = []

def draw_events_in_window(t0, t1):
    global event_artists
    # remove old artists
    for a in event_artists:
        try:
            a.remove()
        except:
            pass
    event_artists = []

    # pick events inside window
    idx = np.where((times >= t0) & (times <= t1))[0]
    if idx.size == 0:
        fig.canvas.draw_idle()
        return

    ymin, ymax = ax.get_ylim()
    y_text = ymax - 0.05*(ymax - ymin)

    for i in idx:
        tt = times[i]
        c = int(codes[i])
        # vertical line
        vl = ax.axvline(tt, ymin=0.02, ymax=0.98, linestyle='--', linewidth=0.8, alpha=0.8, zorder=3)
        event_artists.append(vl)
        # small rotated label
        lbl = labels.get(c, str(c))
        txt = ax.text(tt, y_text, lbl, rotation=90, va='top', ha='center', fontsize=7, zorder=4)
        event_artists.append(txt)

    fig.canvas.draw_idle()

def update(val):
    start = scroll_slider.val
    window = zoom_slider.val
    # clamp start
    if start + window > times[-1]:
        start = max(0.0, times[-1] - window)
        scroll_slider.set_val(start)
    ax.set_xlim(start, start + window)
    draw_events_in_window(start, start + window)

scroll_slider.on_changed(update)
zoom_slider.on_changed(update)

# initial draw
draw_events_in_window(0, init_window)
plt.show()
