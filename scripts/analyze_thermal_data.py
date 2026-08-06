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

if not DATA_PATH.exists():
    print(f"Error: {DATA_PATH} not found. Please run extraction first.")
    exit(1)

df = pd.read_csv(DATA_PATH)
df['session_date'] = pd.to_datetime(df['session_date'])

# Separate Jul 15 individual data for detailed analysis
df_july15 = df[df['session_id'] == 'S20260715'].copy()

# 1. Summary Statistics (July 15)
summary_stats = df_july15.groupby(['variety', 'treatment']).agg({
    'mean_c': ['mean', 'std', 'min', 'max'],
    'delta_t_air': ['mean', 'std']
}).reset_index()
# Flatten columns
summary_stats.columns = ['_'.join(col).strip('_') for col in summary_stats.columns.values]
summary_stats.to_csv(PROCESSED_DIR / "thermal_summary_by_variety.csv", index=False)

# 2. Stress Degree Day (SDD) for July 15 (just cumulative delta_t over sessions, but we only have individual labels for Jul 15)
# So SDD across sessions is tricky because jul 13/14 are paired. Let's just output the delta_t_air for Jul 15 as current SDD approximation per plant
sdd_df = df_july15[['plant_id', 'variety', 'treatment', 'delta_t_air']].copy()
sdd_df.rename(columns={'delta_t_air': 'sdd_c'}, inplace=True)
sdd_df.to_csv(PROCESSED_DIR / "sdd_results.csv", index=False)

# 3. Statistical Tests
# Paired t-tests for Control vs Regular per variety on July 15
stats_results = []
for variety in df_july15['variety'].unique():
    var_df = df_july15[df_july15['variety'] == variety]
    control_vals = var_df[var_df['treatment'] == 'Control']['mean_c'].values
    regular_vals = var_df[var_df['treatment'] == 'Regular']['mean_c'].values
    
    if len(control_vals) > 0 and len(regular_vals) > 0:
        # Just simple difference since it's 1-to-1 in Jul 15 (Control vs Regular for the variety)
        # Technically n=1 per treatment per variety on Jul 15, so we can't do a t-test per variety.
        diff = control_vals[0] - regular_vals[0]
        stats_results.append({
            'variety': variety,
            'control_mean_c': control_vals[0],
            'regular_mean_c': regular_vals[0],
            'difference': diff
        })

stats_df = pd.DataFrame(stats_results)
if not stats_df.empty:
    stats_df = stats_df.sort_values('difference', ascending=False)
    stats_df.to_csv(PROCESSED_DIR / "statistical_results.csv", index=False)

# 4. Visualizations

# General plotting settings
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
sns.set_theme(style="whitegrid", palette="colorblind")

# Order varieties by mean temperature in Control group
if not df_july15.empty:
    variety_order = df_july15[df_july15['treatment'] == 'Control'].groupby('variety')['mean_c'].mean().sort_values(ascending=False).index

    # a. Box plot
    plt.figure(figsize=(14, 8))
    sns.barplot(x='variety', y='mean_c', hue='treatment', data=df_july15, order=variety_order)
    plt.title('Mean Canopy Temperature by Variety and Treatment (July 15)', fontsize=16)
    plt.ylabel('Mean Temperature (°C)', fontsize=14)
    plt.xlabel('Variety', fontsize=14)
    plt.xticks(rotation=45, ha='right')
    plt.legend(title='Treatment')
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "variety_treatment_barplot.png", dpi=300)
    plt.close()

    # c. Delta T bar chart
    plt.figure(figsize=(14, 8))
    sns.barplot(x='variety', y='delta_t_air', hue='treatment', data=df_july15, order=variety_order)
    plt.title('ΔT (Canopy - Air) by Variety and Treatment (July 15)', fontsize=16)
    plt.ylabel('ΔT (°C)', fontsize=14)
    plt.xlabel('Variety', fontsize=14)
    plt.xticks(rotation=45, ha='right')
    plt.axhline(0, color='black', linestyle='--')
    plt.legend(title='Treatment')
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "delta_t_comparison.png", dpi=300)
    plt.close()

    # e. Treatment effect plot
    if not stats_df.empty:
        plt.figure(figsize=(10, 8))
        sns.barplot(x='difference', y='variety', data=stats_df, color='skyblue')
        plt.title('Treatment Effect (Control - Regular Mean Temp) by Variety', fontsize=16)
        plt.xlabel('Temperature Difference (°C)', fontsize=14)
        plt.ylabel('Variety', fontsize=14)
        plt.axvline(0, color='black', linestyle='--')
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / "treatment_effect.png", dpi=300)
        plt.close()

    # f. Category comparison
    plt.figure(figsize=(10, 6))
    sns.boxplot(x='group_type', y='mean_c', hue='treatment', data=df_july15)
    plt.title('Mean Temperature by Cultivar Type and Treatment', fontsize=16)
    plt.ylabel('Mean Temperature (°C)', fontsize=14)
    plt.xlabel('Group Type', fontsize=14)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "category_comparison.png", dpi=300)
    plt.close()

# b. & d. Trajectory and Heatmap require data from all sessions
# Since Jul 13/14 are paired full-frame, the mean temp represents BOTH plants.
# It is tricky to compare directly with Jul 15. Let's plot the "pair" mean over time.
df_grouped = df.groupby(['session_date', 'variety'])['mean_c'].mean().reset_index()

plt.figure(figsize=(14, 8))
sns.lineplot(x='session_date', y='mean_c', hue='variety', data=df_grouped, marker='o', linewidth=2)
plt.title('Mean Temperature Trajectory across Sessions (Jul 13-14 Paired, Jul 15 Avg)', fontsize=16)
plt.ylabel('Mean Temperature (°C)', fontsize=14)
plt.xlabel('Session Date', fontsize=14)
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
plt.savefig(FIGURES_DIR / "temperature_trajectory.png", dpi=300)
plt.close()

heatmap_data = df_grouped.pivot(index='variety', columns='session_date', values='mean_c')
plt.figure(figsize=(10, 10))
sns.heatmap(heatmap_data, annot=True, fmt=".2f", cmap="YlOrRd")
plt.title('Mean Temperature Heatmap by Variety and Session', fontsize=16)
plt.ylabel('Variety', fontsize=14)
plt.xlabel('Session Date', fontsize=14)
plt.tight_layout()
plt.savefig(FIGURES_DIR / "variety_session_heatmap.png", dpi=300)
plt.close()

print("Analysis and visualizations completed. Check processed/figures/")
