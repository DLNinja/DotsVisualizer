import numpy as np
import pandas as pd

# --- Settings ---
fs = 1024

codes = np.fromfile("Dots_30_001/Dots_30_001-Event-Codes.bin", dtype='<i4')
samples = np.fromfile("Dots_30_001/Dots_30_001-Event-Timestamps.bin", dtype='<i4')
times = samples / fs

# --- Event labels ---
event_labels = {
    128: "Fixation",
    129: "Stimulus_ON",
    150: "End_Fixation",
    1: "Keypress_L",
    2: "Keypress_S",
    3: "Keypress_A",
    131: "Verbal_Response",
    132: "Space",
}

# --- Collect trials ---
trials = []
current = None

for c, t in zip(codes, times):
    if c == 128:  # Start new trial
        current = {"Fixation": t}
    elif current is not None:
        if c in event_labels:
            current[event_labels[c]] = t
        if c == 132:  # Trial ends
            # Compute reaction time (Stimulus_ON -> first keypress)
            rt = None
            stim_t = current.get("Stimulus_ON", None)
            if stim_t is not None:
                for k in ["Keypress_L", "Keypress_S", "Keypress_A"]:
                    if k in current:
                        rt = current[k] - stim_t
                        break
            current["Reaction_Time"] = rt
            trials.append(current)
            current = None

# --- Convert to DataFrame ---
df = pd.DataFrame(trials)

# Ensure all expected columns exist
expected_cols = ["Fixation", "Stimulus_ON", "End_Fixation",
                 "Keypress_L", "Keypress_S", "Keypress_A",
                 "Verbal_Response", "Space", "Reaction_Time"]
for col in expected_cols:
    if col not in df:
        df[col] = None

df = df[expected_cols]  # order columns

# --- Save CSV ---
df.to_csv("trials.csv", index=False)
print("Saved trials.csv with", len(df), "trials")
print(df.head())
