import pandas as pd

csv1 = "trials.csv"
csv2 = "Dots_30_001/Dots_30_001-trialinfo copy.csv"

df1 = pd.read_csv(csv1)
df2 = pd.read_csv(csv2)

if len(df1) != len(df2):
    raise ValueError(f"Row count mismatch: {len(df1)} vs {len(df2)}")

df_combined = pd.concat([df1.reset_index(drop=True),
                         df2.reset_index(drop=True)], axis=1)

df_combined.to_csv("trials_combined.csv", index=False)

print("Combined CSV saved as trials_combined.csv with shape", df_combined.shape)
print("Columns in combined file:", df_combined.columns.tolist())

