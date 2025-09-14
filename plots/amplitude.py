import numpy as np
import pandas as pd
import os
import matplotlib.pyplot as plt

df = pd.read_csv("trials_combined.csv")

zone_colors = {
    "occipital": "red",
    "frontal": "blue",
    "parietal": "green",
    "left temporal": "purple",
    "right temporal": "orange",
    "unknown": "gray"
}

components = ["C1", "P1", "N1", "P2", "N2", "P3"]

brain_zones = {
    "occipital": [12,13,14,15,16,20,21,22,23,24,25,26,27,28,29],
    "frontal": [76,77,78,79,80,81,82,83,89,90,91,92],
    "parietal": [0,1,32,33,51,64,65,74,86,87,96,97,110,111],
    "left temporal": [103,104,105,116,117,118,119,120,121,125,126,127],
    "right temporal": [41,42,43,45,46,47,55,56,57,58,59,60],
}

def electrode_to_file(electrode_idx):
    block = electrode_idx // 32
    offset = electrode_idx % 32 + 1
    letter = ["A", "B", "C", "D"][block]
    return f"Dots_30_001/Dots_30_001-{letter}{offset}.bin"

def compute_stimulus_locked_erp(df, signal_file, pre_stim=0.2, post_stim=1.0, fs=1024):
    data = np.fromfile(signal_file, dtype=np.float32)
    segments = []

    for _, trial in df.iterrows():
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

    segments = np.stack(segments)
    erp = np.nanmean(segments, axis=0)
    erp_std = np.nanstd(segments, axis=0)
    times = np.linspace(-pre_stim, post_stim, segments.shape[1])
    return times, erp, erp_std

def plot_erp_waveforms(df, fs=1024, vis_conditions=[0.0,0.05,0.10,0.15,0.20,0.25], accuracy_level=1):
    plt.figure(figsize=(15,8))
    for zone, electrodes in brain_zones.items():
        plt.subplot(2,3,list(brain_zones.keys()).index(zone)+1)
        for vis in vis_conditions:
            df_sub = df[(np.isclose(df["G"], vis)) & (df["Accuracy"]==accuracy_level) & (df["GoodTrialsManual"]==1)]
            if df_sub.empty:
                continue

            erps = []
            for elec in electrodes:
                signal_file = electrode_to_file(elec)
                if not os.path.exists(signal_file):
                    continue
                times, erp, _ = compute_stimulus_locked_erp(df_sub, signal_file)
                erps.append(erp)
            if len(erps)==0:
                continue
            erp_mean = np.mean(erps, axis=0)

            plt.plot(times, erp_mean*1e6, label=f"Vis={vis}")
        plt.axvline(0, color='k', linestyle='--')
        plt.title(zone)
        plt.xlabel("Time (s)")
        plt.ylabel("µV")
        plt.legend()
    plt.suptitle(f"ERP Waveforms (Accuracy={accuracy_level})")
    plt.tight_layout()
    plt.show()

def plot_component_amplitudes(csv_path="erp_components_all.csv", component="P3"):
    df = pd.read_csv(csv_path)
    
    brain_zones = df["zone"].unique()
    accuracy_levels = sorted(df["accuracy"].unique())
    
    n_acc = len(accuracy_levels)
    fig, axes = plt.subplots(1, n_acc, figsize=(5*n_acc, 5), sharey=True)  # 1 row, n_acc columns

    if n_acc == 1:
        axes = [axes]

    for i, acc in enumerate(accuracy_levels):
        ax = axes[i]
        df_acc = df[df["accuracy"]==acc]
        vis_values = sorted(df_acc["visibility"].unique())
        
        for zone in brain_zones:
            if zone.lower() == "unknown":
                continue
            df_zone = df_acc[df_acc["zone"]==zone]
            avg_amplitudes = []
            for vis in vis_values:
                df_vis = df_zone[df_zone["visibility"]==vis]
                if len(df_vis) == 0:
                    avg_amplitudes.append(float('nan'))
                else:
                    avg_amplitudes.append(df_vis[f"{component}_amp_uV"].mean())
            
            ax.plot(vis_values, avg_amplitudes, 'o-', label=zone)
        
        ax.set_xlabel("Visibility")
        ax.set_title(f"Accuracy = {acc}")
        if i == 0:
            ax.set_ylabel(f"{component} Amplitude (µV)")
        ax.legend()
    
    plt.suptitle(f"Average {component} Amplitudes by Brain Zone")
    plt.tight_layout(rect=[0,0,1,0.95])
    plt.show()


#plot_erp_waveforms(df, accuracy_level=2)
#plot_component_amplitudes(component="P3")

def plot_latency_by_zone(csv_path="erp_components_all.csv", component="P3"):
    df = pd.read_csv(csv_path)
    
    brain_zones = [z for z in df["zone"].unique() if z.lower() != "unknown"]
    accuracy_levels = sorted(df["accuracy"].unique())
    
    fig, axes = plt.subplots(1, len(accuracy_levels), figsize=(5*len(accuracy_levels), 5), sharey=True)
    if len(accuracy_levels) == 1:
        axes = [axes]

    for i, acc in enumerate(accuracy_levels):
        ax = axes[i]
        df_acc = df[df["accuracy"]==acc]
        vis_values = sorted(df_acc["visibility"].unique())
        
        for zone in brain_zones:
            df_zone = df_acc[df_acc["zone"]==zone]
            avg_latencies = []
            for vis in vis_values:
                df_vis = df_zone[df_zone["visibility"]==vis]
                if len(df_vis) == 0:
                    avg_latencies.append(float('nan'))
                else:
                    avg_latencies.append(df_vis[f"{component}_lat_ms"].mean()*1000)  # convert to ms
            
            ax.plot(vis_values, avg_latencies, 'o-', label=zone)
        
        ax.set_xlabel("Visibility")
        ax.set_title(f"Accuracy = {acc}")
        if i == 0:
            ax.set_ylabel(f"{component} Latency (ms)")
        ax.legend()
    
    plt.suptitle(f"Average {component} Latencies by Brain Zone")
    plt.tight_layout(rect=[0,0,1,0.95])
    plt.show()

plot_latency_by_zone()