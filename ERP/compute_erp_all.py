import numpy as np
import pandas as pd
import os
import matplotlib.pyplot as plt

fs = 1024               
pre_stim = 0.2          # 200 ms pre-stimulus
post_stim = 1.0         # 1 s post-stimulus window
vis_conditions = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
accuracy_values = [0, 1, 2, 3]

component_windows = {
    "C1": (0.05, 0.07),
    "P1": (0.08, 0.13),
    "N1": (0.10, 0.20),
    "P2": (0.18, 0.25),
    "N2": (0.20, 0.35),
    "P3": (0.25, 0.50)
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

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
csv_path = os.path.join(parent_dir, "trials_combined.csv")
df = pd.read_csv(csv_path)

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
    return latency, amplitude

results = []

for electrode in range(128):
    signal_file = f"Dots_30_001/Dots_30_001-{electrode_to_filename(electrode)}.bin"
    
    for vis in vis_conditions:
        for acc in accuracy_values:
            times, erp, erp_std = compute_stimulus_locked_erp(df, signal_file, vis, acc,
                                                              pre_stim, post_stim, fs)
            if erp is None:
                continue
            
            row = {
                "electrode": electrode,
                "zone": next((z for z, lst in brain_zones.items() if electrode in lst), "unknown"),
                "visibility": vis,
                "accuracy": acc
            }
            
            for comp in component_windows.keys():
                latency, amp = detect_peak(times, erp, comp)
                row[f"{comp}_lat_ms"] = latency*1000 if latency is not None else np.nan
                row[f"{comp}_amp_uV"] = amp if amp is not None else np.nan
            
            results.append(row)

results_df = pd.DataFrame(results)
results_df.to_csv("erp_components_all.csv", index=False)
print("Saved ERP components to erp_components_all.csv")

# # Plot ERP by brain zones
# plt.figure(figsize=(12,6))

# for zone, electrodes in brain_zones.items():
#     zone_segments = []
    
#     for elec in electrodes:
#         signal_file = f"Dots_30_001/Dots_30_001-{electrode_to_filename(elec)}.bin"
#         times, erp, _ = compute_stimulus_locked_erp(df, signal_file, 0.25, 1, pre_stim, post_stim, fs)
#         if erp is not None:
#             zone_segments.append(erp)
    
#     if not zone_segments:
#         continue
    
#     zone_erp = np.mean(np.stack(zone_segments), axis=0)
#     plt.plot(times, zone_erp*1e6, label=zone)

# plt.axvline(0, color="k", linestyle="--")
# plt.axhline(0, color="k", linestyle=":")
# plt.xlabel("Time (s)")
# plt.ylabel("Amplitude (µV)")
# plt.title("ERP by Brain Zones (visibility=0.25, accuracy=1)")
# plt.legend()
# plt.show()
