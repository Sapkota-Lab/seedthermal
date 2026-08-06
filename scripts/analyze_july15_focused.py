import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats

PROJECT_ROOT = Path("/Users/lenquanhone/SapkotaLab/SeedThermal")
PROCESSED_DIR = PROJECT_ROOT / "processed"
FIGURES_DIR = PROCESSED_DIR / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

DATA_PATH = PROCESSED_DIR / "thermal_data_all_sessions.csv"
df = pd.read_csv(DATA_PATH)

# Focus strictly on July 15
df15 = df[df['session_id'] == 'S20260715'].copy()

# Pivot to have Control and Regular side-by-side for each variety
pivot_df = df15.pivot(index=['variety', 'group_type'], columns='treatment', values='mean_c').reset_index()
pivot_df['diff_C_minus_R'] = pivot_df['Control'] - pivot_df['Regular']

# Save the focused July 15 data
pivot_df = pivot_df.sort_values('diff_C_minus_R', ascending=False)
pivot_df.to_csv(PROCESSED_DIR / "july15_treatment_differences.csv", index=False)

# ---- Group Level Statistics ----
print("=== July 15: Control vs Regular Treatment Effects ===")

# Overall paired t-test (Control vs Regular for all 16 varieties)
t_stat, p_val = stats.ttest_rel(pivot_df['Control'], pivot_df['Regular'])
print(f"Overall Paired t-test (n=16): t={t_stat:.3f}, p={p_val:.4f}")
print(f"Mean Control: {pivot_df['Control'].mean():.2f}°C, Mean Regular: {pivot_df['Regular'].mean():.2f}°C")
print("-" * 40)

# By Group Type (Breeding Line vs Named Cultivar)
for group in pivot_df['group_type'].unique():
    group_df = pivot_df[pivot_df['group_type'] == group]
    t_stat_g, p_val_g = stats.ttest_rel(group_df['Control'], group_df['Regular'])
    mean_diff = group_df['diff_C_minus_R'].mean()
    print(f"Group: {group} (n={len(group_df)})")
    print(f"  Mean Difference (Control - Regular): {mean_diff:.3f}°C")
    print(f"  Paired t-test: t={t_stat_g:.3f}, p={p_val_g:.4f}")
print("====================================================\n")

# ---- High-Quality Visualizations ----
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']

# 1. Dumbbell Plot (Paired Dot Plot) for Control vs Regular
# Sort by the Control temperature
plot_df = pivot_df.sort_values('Control', ascending=True).reset_index(drop=True)

fig, ax = plt.subplots(figsize=(10, 10))

# Draw lines connecting the pairs
ax.hlines(y=plot_df.index, xmin=plot_df[['Control', 'Regular']].min(axis=1), 
          xmax=plot_df[['Control', 'Regular']].max(axis=1), color='grey', alpha=0.5, zorder=1)

# Draw points
ax.scatter(plot_df['Regular'], plot_df.index, color='#1f77b4', alpha=1, s=100, label='Regular (Watered)', zorder=2)
ax.scatter(plot_df['Control'], plot_df.index, color='#d62728', alpha=1, s=100, label='Control (Stressed)', zorder=2)

# Set labels and title
ax.set_yticks(plot_df.index)
ax.set_yticklabels(plot_df['variety'])
ax.set_xlabel('Mean Canopy Temperature (°C)', fontsize=14)
ax.set_ylabel('Variety', fontsize=14)
ax.set_title('July 15: Canopy Temperature by Variety and Treatment', fontsize=16)

# Add text for difference
for idx, row in plot_df.iterrows():
    diff = row['diff_C_minus_R']
    x_pos = max(row['Control'], row['Regular']) + 0.05
    color = 'red' if diff > 0 else 'blue'
    ax.text(x_pos, idx, f"{diff:+.2f}°C", va='center', color=color, fontsize=10)

ax.legend(loc='lower right')
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig(FIGURES_DIR / "july15_paired_dumbbell.png", dpi=300)
plt.close()

# 2. Bar Chart of Temperature Differences by Group
fig, ax = plt.subplots(figsize=(12, 8))
# Sort by difference
plot_df2 = pivot_df.sort_values('diff_C_minus_R', ascending=False)
colors = ['#2ca02c' if g == 'named_cultivar' else '#ff7f0e' for g in plot_df2['group_type']]

bars = ax.bar(plot_df2['variety'], plot_df2['diff_C_minus_R'], color=colors)
ax.axhline(0, color='black', linestyle='-', linewidth=1)

# Custom legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='#2ca02c', label='Named Cultivar'),
                   Patch(facecolor='#ff7f0e', label='Breeding Line')]
ax.legend(handles=legend_elements, loc='upper right')

ax.set_ylabel('Temperature Difference: Control - Regular (°C)', fontsize=14)
ax.set_xlabel('Variety', fontsize=14)
ax.set_title('July 15: Stress Response (Control - Regular Canopy Temp)', fontsize=16)
plt.xticks(rotation=45, ha='right')
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig(FIGURES_DIR / "july15_treatment_difference_bars.png", dpi=300)
plt.close()

print("Focused July 15 visualizations generated in processed/figures/")
