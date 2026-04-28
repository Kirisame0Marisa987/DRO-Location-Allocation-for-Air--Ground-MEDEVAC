import sys
sys.stdout.reconfigure(line_buffering=True)
print("Starting script...", flush=True)

import matplotlib
matplotlib.use('Agg')
print("matplotlib backend set", flush=True)

import matplotlib.pyplot as plt
import numpy as np
print("imports done", flush=True)

output_dir = r"c:\Users\admin\Desktop\Location\Project_structure\medevac_loc\out\paper_assets\figures"
print(f"Output directory: {output_dir}", flush=True)

labels = ['B1 Ground-only', 'B2 Air-only', 'B3 Euclidean-air', 'B4 Proposed']
benchmarks = {
    'B1': {'sa_total': 46.41, 'sa_min': 0.1076, 'cost': 344, 'avg_time': 33.30, 'gh': 1.0},
    'B2': {'sa_total': 73.53, 'sa_min': 0.1979, 'cost': 665, 'avg_time': 23.36, 'gh': 1.0},
    'B3': {'sa_total': 73.04, 'sa_min': 0.1718, 'cost': 1009, 'avg_time': 23.57, 'gh': 1.0},
    'B4': {'sa_total': 76.57, 'sa_min': 0.1979, 'cost': 1009, 'avg_time': 22.71, 'gh': 1.0},
}

x = np.arange(len(labels)); width = 0.24
print("Data prepared", flush=True)

# Variant B: SA total, SA min, Cost
print("Creating Figure8_variantB...", flush=True)
fig, ax = plt.subplots(figsize=(9.5, 5.2))
y1 = [benchmarks[k]['sa_total'] for k in ['B1','B2','B3','B4']]
y2 = [benchmarks[k]['sa_min']*100 for k in ['B1','B2','B3','B4']]
y3 = [benchmarks[k]['cost'] for k in ['B1','B2','B3','B4']]
ax.bar(x - width, y1, width=width, label='SA total', color='#2a9d8f')
ax.bar(x, y2, width=width, label='SA min (x100)', color='#e76f51')
ax.bar(x + width, y3, width=width, label='Cost', color='#264653')
ax.set_xticks(x); ax.set_xticklabels(labels, rotation=15)
ax.set_title('Figure 8B. SA Total vs SA Min vs Cost (B1-B4)')
ax.grid(axis='y', alpha=0.25); ax.legend()
fig.tight_layout()
fig.savefig(f'{output_dir}\\Figure8_variantB.png', dpi=150)
plt.close()
print("Figure8_variantB.png saved", flush=True)

# Variant C: SA total, Avg Evac Time, Cost
print("Creating Figure8_variantC...", flush=True)
fig, ax = plt.subplots(figsize=(9.5, 5.2))
y1 = [benchmarks[k]['sa_total'] for k in ['B1','B2','B3','B4']]
y2 = [benchmarks[k]['avg_time'] for k in ['B1','B2','B3','B4']]
y3 = [benchmarks[k]['cost'] for k in ['B1','B2','B3','B4']]
ax.bar(x - width, y1, width=width, label='SA total', color='#2a9d8f')
ax.bar(x, y2, width=width, label='Avg evacuation time', color='#e76f51')
ax.bar(x + width, y3, width=width, label='Cost', color='#264653')
ax.set_xticks(x); ax.set_xticklabels(labels, rotation=15)
ax.set_title('Figure 8C. SA Total vs Avg Evac Time vs Cost (B1-B4)')
ax.grid(axis='y', alpha=0.25); ax.legend()
fig.tight_layout()
fig.savefig(f'{output_dir}\\Figure8_variantC.png', dpi=150)
plt.close()
print("Figure8_variantC.png saved", flush=True)

print("All done!", flush=True)