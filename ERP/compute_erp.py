import numpy as np
import pandas as pd
import os
import matplotlib.pyplot as plt

fs = 1024               
pre_stim = 0.2          # 200 ms pre-stimulus for baseline
post_stim = 1.0         # 1 s post-stimulus window
electrode = "A29"
visibility = 0.25
vis_conditions = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")
df = pd.read_csv(csv_path)

def compute_stimulus_locked_erp(df, signal_file, electrode, visibility,
                                pre_stim=0.2, post_stim=1.0, fs=1024):
    data = np.fromfile(signal_file, dtype=np.float32)
    
    matching_trials = df[(np.isclose(df["G"], visibility)) & (df["Accuracy"] == 1) & (df["GoodTrialsManual"] == 1)]
    n_trials = len(matching_trials)
    if n_trials == 0:
        raise ValueError(f"No trials found for visibility {visibility}")
    
    segments = []
    
    for idx, trial in matching_trials.iterrows():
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
    
    segments_arr = np.stack(segments)  # shape (n_trials, n_timepoints)
    
    erp = np.nanmean(segments_arr, axis=0)
    erp_std = np.nanstd(segments_arr, axis=0)
    
    times = np.linspace(-pre_stim, post_stim, segments_arr.shape[1])
    
    return times, erp, erp_std

def detect_peak(times, erp, component="P1"):
    """
    Detect standard ERP components in given ERP waveform.
    """
    windows = {
        "C1": (0.05, 0.07),
        "P1": (0.08, 0.13),
        "N1": (0.10, 0.20),
        "P2": (0.18, 0.25),
        "N2": (0.20, 0.3),
        "P3": (0.25, 0.50)
    }
    
    if component not in windows:
        raise ValueError("Unknown component")
    
    t_min, t_max = windows[component]
    idx_window = np.where((times>=t_min) & (times<=t_max))[0]
    
    if component.startswith("P"):
        peak_idx = idx_window[np.argmax(erp[idx_window])]
    else:
        peak_idx = idx_window[np.argmin(erp[idx_window])]
    
    latency = times[peak_idx]
    amplitude = erp[peak_idx]
    
    return latency, amplitude, peak_idx


signal_file = "Dots_30_001/Dots_30_001-A29.bin"

if not os.path.exists(signal_file):
    print("File doesn't exist!")
else:

    times, erp, erp_std = compute_stimulus_locked_erp(df, signal_file, electrode, visibility,
                                                    pre_stim=0.2, post_stim=1.0, fs=fs)

    components = ["C1", "P1", "N1", "P2", "N2", "P3"]
    peaks = {}
    for comp in components:
        latency, amp, idx = detect_peak(times, erp, comp)
        peaks[comp] = {"latency": latency, "amplitude": amp, "index": idx}
        print(f"{comp}: latency = {latency*1000:.1f} ms, amplitude = {amp:.2f} µV")

    plt.figure(figsize=(12,5))
    plt.plot(times, erp*1e6, label="ERP", color="blue")
    plt.fill_between(times, (erp-erp_std)*1e6, (erp+erp_std)*1e6, color='gray', alpha=0.3)

    for comp in components:
        idx = peaks[comp]["index"]
        plt.plot(times[idx], erp[idx]*1e6, 'o', label=f"{comp} ({peaks[comp]['latency']*1000:.0f} ms)")

    plt.axvline(0, color='k', linestyle='--', label="Stimulus onset")
    plt.xlabel("Time (s)")
    plt.ylabel("Amplitude (µV)")
    plt.title(f"ERP at {electrode}, Visibility {visibility}")
    plt.legend()
    plt.show()

    # plt.figure(figsize=(8,4))
    # plt.plot(times, erp*1e6, label="ERP")  # scale to µV
    # plt.fill_between(times, (erp-erp_std)*1e6, (erp+erp_std)*1e6, color='gray', alpha=0.3)
    # plt.axvline(0, color='k', linestyle='--', label="Stimulus onset")
    # plt.xlabel("Time (s)")
    # plt.ylabel("Amplitude (µV)")
    # plt.title(f"ERP at {electrode}, Visibility {visibility}")
    # plt.legend()
    # plt.show()

    # plt.figure(figsize=(10,5))

    # for vis in vis_conditions:
    #     times, erp, erp_std = compute_stimulus_locked_erp(df, signal_file, electrode, vis,
    #                                                     pre_stim=0.2, post_stim=1.0, fs=fs)
        
    #     # Plot ERP
    #     plt.plot(times, erp*1e6, label=f"Visibility {vis}")  # ERP in µV
    #     plt.fill_between(times, (erp-erp_std)*1e6, (erp+erp_std)*1e6, alpha=0.2)

    # plt.axvline(0, color='k', linestyle='--', label="Stimulus onset")
    # plt.xlabel("Time (s)")
    # plt.ylabel("Amplitude (µV)")
    # plt.title(f"ERPs at {electrode} across visibility conditions")
    # plt.legend()
    # plt.show()

erp_all_vis = []
for vis in vis_conditions:
    try:
        _, erp_vis, _ = compute_stimulus_locked_erp(df, signal_file, electrode, vis,
                                                    pre_stim=0.2, post_stim=1.0, fs=fs)
        erp_all_vis.append(erp_vis)
    except ValueError:
        continue

if len(erp_all_vis) > 0:
    erp_avg_vis = np.nanmean(np.stack(erp_all_vis), axis=0)
else:
    erp_avg_vis = None

plt.figure(figsize=(12,5))
plt.plot(times, erp*1e6, label=f"ERP (Visibility {visibility})", color="blue")
plt.fill_between(times, (erp-erp_std)*1e6, (erp+erp_std)*1e6, color='gray', alpha=0.3)

if erp_avg_vis is not None:
    plt.plot(times, erp_avg_vis*1e6, label="ERP averaged across visibilities", color="red", linestyle='--')

for comp in components:
    idx = peaks[comp]["index"]
    plt.plot(times[idx], erp[idx]*1e6, 'o', label=f"{comp} ({peaks[comp]['latency']*1000:.0f} ms)")

plt.axvline(0, color='k', linestyle='--', label="Stimulus onset")
plt.xlabel("Time (s)")
plt.ylabel("Amplitude (µV)")
plt.title(f"ERP at {electrode}, Visibility {visibility}")
plt.legend()
plt.show()