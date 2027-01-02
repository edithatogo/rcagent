"""Reproduce descriptive figures from retained samples; ranges are not CIs."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['svg.hashsalt'] = 'pedigree-scalability-v1'
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[2]
summary = json.loads((BASE / 'evidence/scalability-v1/summary.json').read_text())
fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2), constrained_layout=True)
for topology, label, colour, marker in [('wide', 'Wide sibling family', '#176a9c', 'o'), ('deep', 'Deep single-parent ancestry', '#b34c20', 's')]:
    rows = [row for row in summary['rows'] if row['topology'] == topology]
    people = [row['people'] for row in rows]
    medians = [row['medianPipelineMs'] for row in rows]
    lower = [row['medianPipelineMs'] - row['minimumPipelineMs'] for row in rows]
    upper = [row['maximumPipelineMs'] - row['medianPipelineMs'] for row in rows]
    axes[0].errorbar(people, medians, yerr=[lower, upper], label=label, color=colour, marker=marker, capsize=3)
    axes[1].plot(people, [row['maximumProcessRssKiB'] / 1024 for row in rows], label=label, color=colour, marker=marker)
for axis in axes:
    axis.set_xlabel('Represented people')
    axis.set_xticks([10, 25, 50, 100, 200])
    axis.grid(axis='y', color='#dddddd', linewidth=0.6)
    axis.spines[['top', 'right']].set_visible(False)
axes[0].set_ylabel('Validation + layout + rendering time (ms)')
axes[0].set_title('Median and observed range; three cold processes')
axes[1].set_ylabel('Largest process peak RSS (MiB)')
axes[1].set_title('Maximum observed across three processes')
axes[1].legend(loc='upper left', frameon=False, fontsize=8)
for extension in ['png', 'pdf', 'svg']:
    output = BASE / ('evidence/scalability-v1/figure.' + extension)
    metadata = {'Date': None} if extension == 'svg' else {'CreationDate': None, 'ModDate': None} if extension == 'pdf' else {}
    fig.savefig(output, dpi=200, metadata=metadata)
    if extension == 'svg':
        output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines()) + '\n')
plt.close(fig)
