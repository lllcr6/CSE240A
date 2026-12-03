# Branch Predictor Parameter Experiments

## Methodology

Each configuration was evaluated on all six public traces. Mean misprediction rate is the unweighted arithmetic mean of the six trace rates, calculated from integer miss counts. Each trace starts a fresh process. Builds use cc -O2 -std=c99; runtime includes startup and trace parsing but excludes decompression. Each run was measured once, so runtime differences are descriptive rather than statistically established.

Gshare and Tournament configurations are retained without a memory limit. Perceptron configurations must use at most 65,792 state bits, following the instructor clarification supplied with this report: the limit concerns actual predictor state usage, not malloc size. Of the 30 previously measured configurations, 28 are retained here (168 trace runs). The 512/30/72 and 1024/30/72 Perceptron configurations exceed the limit and are excluded from all tables and best-configuration selection. Original measurements remain in results.json and summary.json for provenance; no new runs were needed for this report revision.

## Memory definitions

- **Used state (bits):** the predictor state capacity counted for the assignment, rather than the number of entries visited by a trace. For Gshare: 2×2^g + g. For Tournament: 4×2^g + 2×2^l + l×2^p + g. For Perceptron: 8×N×(H+1) + H + 32, including signed 8-bit weights/biases, H history bits, and a conservatively counted 32-bit cached score. Constants and indexing masks are not adaptive state.
- **Allocated state (bits):** C storage capacity of active tables plus history registers, masks, and cached score. Gshare: 8×(2^g + 8). Tournament: 8×(2×2^g + 2^l + 4×2^p + 16). Perceptron: 8×(N×(H+1) + 8). These calculated capacities exclude pointers, allocator metadata, alignment, and common driver variables; they are not measured heap footprints.
All memory values in the tables are in bits (1 byte = 8 bits). Only Used state determines Perceptron eligibility.

## Gshare

Parameters: global history bits g.

| Parameters | Mean miss rate (%) | Used state (bits) | Allocated state (bits) | Total time (s) |
| --- | ---: | ---: | ---: | ---: |
| 8 | 14.2311 | 520 | 2,112 | 1.883 |
| 10 | 9.4210 | 2,058 | 8,256 | 1.846 |
| 12 | 6.6449 | 8,204 | 32,832 | 1.825 |
| 13 | 5.5993 | 16,397 | 65,600 | 1.789 |
| 14 | 4.8681 | 32,782 | 131,136 | 1.836 |
| 16 | 4.2304 | 131,088 | 524,352 | 1.809 |

Increasing g from 8 to 16 reduces mean misprediction from 14.2311% to 4.2304%. This simultaneously lengthens history and enlarges the counter table, so their individual effects cannot be separated. Returns diminish as capacity grows.

## Tournament

Parameters: global history bits g / local history bits l / PC index bits p.

| Parameters | Mean miss rate (%) | Used state (bits) | Allocated state (bits) | Total time (s) |
| --- | ---: | ---: | ---: | ---: |
| 6/10/10 | 5.5251 | 12,550 | 42,112 | 1.893 |
| 9/6/10 | 5.6578 | 8,329 | 41,600 | 1.936 |
| 9/8/10 | 5.2004 | 10,761 | 43,136 | 1.886 |
| 9/10/6 | 7.3927 | 4,745 | 18,560 | 1.938 |
| 9/10/8 | 5.9572 | 6,665 | 24,704 | 1.886 |
| 9/10/10 | 4.7248 | 14,345 | 49,280 | 1.888 |
| 9/10/12 | 4.1069 | 45,065 | 147,584 | 1.913 |
| 9/10/14 | 3.9923 | 167,945 | 540,800 | 1.958 |
| 9/12/10 | 4.1884 | 22,537 | 73,856 | 2.019 |
| 9/14/10 | 4.0487 | 49,161 | 172,160 | 1.932 |
| 12/10/10 | 4.0543 | 28,684 | 106,624 | 1.900 |
| 14/10/10 | 3.4810 | 77,838 | 303,232 | 1.917 |

Changing one parameter at a time around 9/10/10 improves accuracy in all three dimensions. Global history 6→14 yields 5.5251%→3.4810%; local history 6→14 yields 5.6578%→4.0487%; PC index 6→14 yields 7.3927%→3.9923%. Improvements diminish at larger sizes. Joint changes to all three dimensions were not evaluated.

## Perceptron

Parameters: number of perceptrons N / history bits H / training threshold. All rows meet the 65,792-bit limit.

| Parameters | Mean miss rate (%) | Used state (bits) | Allocated state (bits) | Total time (s) |
| --- | ---: | ---: | ---: | ---: |
| 64/30/72 | 4.3018 | 15,934 | 15,936 | 2.090 |
| 128/30/72 | 3.7609 | 31,806 | 31,808 | 2.068 |
| 256/8/72 | 5.3011 | 18,472 | 18,496 | 1.932 |
| 256/16/72 | 3.9511 | 34,864 | 34,880 | 1.979 |
| 256/24/72 | 3.4073 | 51,256 | 51,264 | 2.031 |
| 256/30/24 | 3.3446 | 63,550 | 63,552 | 1.992 |
| 256/30/48 | 3.2394 | 63,550 | 63,552 | 2.047 |
| 256/30/72 | 3.2533 | 63,550 | 63,552 | 1.921 |
| 256/30/96 | 3.3082 | 63,550 | 63,552 | 2.013 |
| 256/30/128 | 3.3677 | 63,550 | 63,552 | 2.008 |

With 256 entries and threshold 72, increasing history from 8 to 30 reduces mean misprediction from 5.3011% to 3.2533%. At history 30 and threshold 72, increasing entries from 64 to 256 reduces it from 4.3018% to 3.2533%, consistent with reduced PC aliasing. Threshold tuning changes no storage capacity: 48 performs best among tested thresholds at 3.2394%, compared with 3.2533% for 72 and 3.3677% for 128. The best retained configuration uses 63,550 state bits; counting the full 32-bit history container instead gives 63,552 bits, still within the limit.

## Best tested configurations

Best means lowest six-trace mean among eligible measured configurations, not a global optimum. Gshare and Tournament are unrestricted; Perceptron is subject to the state-bit limit.

| Method | Parameters | Mean miss rate (%) | Used state (bits) | Allocated state (bits) | Total time (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Gshare | 16 | 4.2304 | 131,088 | 524,352 | 1.809 |
| Tournament | 14/10/10 | 3.4810 | 77,838 | 303,232 | 1.917 |
| Perceptron | 256/30/48 | 3.2394 | 63,550 | 63,552 | 2.047 |

Perceptron has the lowest mean misprediction rate among these selected configurations. The memory budgets differ, so this is not an equal-budget comparison. The scan varied individual parameters rather than exhaustively searching their combinations, and hidden traces were not evaluated.

## Reproduction and raw data

Run `python3 experiments/sweep.py` to reproduce the original measurements, then `python3 experiments/report.py` to generate this filtered report. The sweep retains historical over-budget measurements; this report applies eligibility filtering. Per-trace branch counts, miss counts, rates, and times are in `results.json`; configuration aggregates are in `summary.json`. Predictor source defaults are unchanged.
