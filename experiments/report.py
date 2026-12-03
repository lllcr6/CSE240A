"""Generate four English tables, applying the state-bit limit only to Custom."""
import json
from pathlib import Path

p = Path(__file__).parent
all_rows = json.loads((p / 'summary.json').read_text())
rows = [r for r in all_rows if r['method'] != 'custom' or r['logical_state_bits'] <= 65792]
names = {'gshare': 'Gshare', 'tournament': 'Tournament', 'custom': 'Perceptron'}
lines = ['# Branch Predictor Parameter Experiments', '',
         '## Methodology', '',
         'Each configuration was evaluated on all six public traces. Mean misprediction rate is the unweighted arithmetic mean of the six trace rates, calculated from integer miss counts. Each trace starts a fresh process. Builds use cc -O2 -std=c99; runtime includes startup and trace parsing but excludes decompression. Each run was measured once, so runtime differences are descriptive rather than statistically established.', '',
         'Gshare and Tournament configurations are retained without a memory limit. Perceptron configurations must use at most 65,792 state bits, following the instructor clarification supplied with this report: the limit concerns actual predictor state usage, not malloc size. Of the 30 previously measured configurations, 28 are retained here (168 trace runs). The 512/30/72 and 1024/30/72 Perceptron configurations exceed the limit and are excluded from all tables and best-configuration selection. Original measurements remain in results.json and summary.json for provenance; no new runs were needed for this report revision.', '',
         '## Memory definitions', '',
         '- **Used state (bits):** the predictor state capacity counted for the assignment, rather than the number of entries visited by a trace. For Gshare: 2×2^g + g. For Tournament: 4×2^g + 2×2^l + l×2^p + g. For Perceptron: 8×N×(H+1) + H + 32, including signed 8-bit weights/biases, H history bits, and a conservatively counted 32-bit cached score. Constants and indexing masks are not adaptive state.',
         '- **Allocated state (bits):** C storage capacity of active tables plus history registers, masks, and cached score. Gshare: 8×(2^g + 8). Tournament: 8×(2×2^g + 2^l + 4×2^p + 16). Perceptron: 8×(N×(H+1) + 8). These calculated capacities exclude pointers, allocator metadata, alignment, and common driver variables; they are not measured heap footprints.',
         'All memory values in the tables are in bits (1 byte = 8 bits). Only Used state determines Perceptron eligibility.', '']


def table(group, summary=False):
    header = '| ' + ('Method | ' if summary else '') + 'Parameters | Mean miss rate (%) | Used state (bits) | Allocated state (bits) | Total time (s) |'
    lines.extend([header, '| ' + ('--- | ' if summary else '') + '--- | ---: | ---: | ---: | ---: |'])
    for r in group:
        method = r['method']
        prefix = names[method] + ' | ' if summary else ''
        params = '/'.join(map(str, r['params']))
        lines.append(f"| {prefix}{params} | {r['mean_rate']:.4f} | {r['logical_state_bits']:,} | {r['allocated_state_bytes'] * 8:,} | {r['seconds']:.3f} |")
    lines.append('')

notes = {
'gshare': ('Parameters: global history bits g.', 'Increasing g from 8 to 16 reduces mean misprediction from 14.2311% to 4.2304%. This simultaneously lengthens history and enlarges the counter table, so their individual effects cannot be separated. Returns diminish as capacity grows.'),
'tournament': ('Parameters: global history bits g / local history bits l / PC index bits p.', 'Changing one parameter at a time around 9/10/10 improves accuracy in all three dimensions. Global history 6→14 yields 5.5251%→3.4810%; local history 6→14 yields 5.6578%→4.0487%; PC index 6→14 yields 7.3927%→3.9923%. Improvements diminish at larger sizes. Joint changes to all three dimensions were not evaluated.'),
'custom': ('Parameters: number of perceptrons N / history bits H / training threshold. All rows meet the 65,792-bit limit.', 'With 256 entries and threshold 72, increasing history from 8 to 30 reduces mean misprediction from 5.3011% to 3.2533%. At history 30 and threshold 72, increasing entries from 64 to 256 reduces it from 4.3018% to 3.2533%, consistent with reduced PC aliasing. Threshold tuning changes no storage capacity: 48 performs best among tested thresholds at 3.2394%, compared with 3.2533% for 72 and 3.3677% for 128. The best retained configuration uses 63,550 state bits; counting the full 32-bit history container instead gives 63,552 bits, still within the limit.')}
for method in names:
    lines.extend(['## ' + names[method], '', notes[method][0], ''])
    table([r for r in rows if r['method'] == method])
    lines.extend([notes[method][1], ''])
lines.extend(['## Best tested configurations', '', 'Best means lowest six-trace mean among eligible measured configurations, not a global optimum. Gshare and Tournament are unrestricted; Perceptron is subject to the state-bit limit.', ''])
best = [min((r for r in rows if r['method'] == m), key=lambda r: r['mean_rate']) for m in names]
table(best, True)
lines.extend(['Perceptron has the lowest mean misprediction rate among these selected configurations. The memory budgets differ, so this is not an equal-budget comparison. The scan varied individual parameters rather than exhaustively searching their combinations, and hidden traces were not evaluated.', '', '## Reproduction and raw data', '', 'Run `python3 experiments/sweep.py` to reproduce the original measurements, then `python3 experiments/report.py` to generate this filtered report. The sweep retains historical over-budget measurements; this report applies eligibility filtering. Per-trace branch counts, miss counts, rates, and times are in `results.json`; configuration aggregates are in `summary.json`. Predictor source defaults are unchanged.', ''])
(p / 'PARAMETER_EXPERIMENTS.md').write_text('\n'.join(lines))
