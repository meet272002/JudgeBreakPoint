# Command execution log

Completed evidence snapshot: 2026-11-28T12:17:54.901787+05:30 (Asia/Calcutta). Baseline commit `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`; working tree contains uncommitted prior remediation.

TASK02 only. All shown model-score distributions, crossings and fixture token/latency values are synthetic controls, not experimental LLM findings. Local analysis timings/memory are actual measurements. No API completions, dataset/model-weight downloads, CUDA retries, deployment, push or TASK03 work occurred.


Initial git status/commit and workspace inventory were recorded before edits (initial_state.json). The supplied TASK02 attachment, README, TASK01B reports/status/risks, current validators/identity/evaluation/merge/similarity/runner and existing tests were inspected. The supplied handover is hash-identical to the complete earlier reviewed version. Large combined source/report output was followed with focused source reads; verbose pip-show licensing output was replaced by concise importlib.metadata probes.

Initial snapshot recorded 87 baseline files. No real data directory exists. Prior docs and baseline source/tests are hash-preserved. New command recording is local to task02; task01b command logs were not appended. Code changes used apply_patch and explicit foreground fixture generation. Shared original prompts/model roles/formulas remain unchanged.

Matplotlib and psutil were absent; the existing NumPy/pandas/SciPy versions were reused. Only these two analysis packages and their required dependencies were installed in .venv. Updated manifests/CPU freeze and pip check passed; no global packages or CUDA downloads were changed. Inline pip-freeze wrote the tested CPU snapshot (exit 0); git diff --check and source compilation passed (exit 0).

Synthetic linked fixtures and deliberate invalid/no-crossing controls were generated under tests/fixtures/synthetic only. Final demos were regenerated with explicit replacement flags after visual label improvements, retaining their prior snapshots locally. Three final PNGs (judge configuration, matched comparison, ordered condition) were visually inspected using view_image; watermark/layout/scales are readable. No real experimental chart was produced.

## Recorded foreground subprocesses

### C01

`.venv/Scripts/python.exe -m pip install matplotlib psutil --no-compile --cache-dir .pip-cache --timeout 120 --report docs/task02/analysis_dependency_installation.json`

Exit 0; elapsed 21.600s; start 2026-11-28T06:19:46.879789+00:00

```text
Collecting matplotlib
  Downloading matplotlib-3.11.2-cp312-cp312-win_amd64.whl.metadata (80 kB)
Collecting psutil
  Downloading psutil-7.2.2-cp37-abi3-win_amd64.whl.metadata (22 kB)
Collecting contourpy>=1.0.1 (from matplotlib)
  Downloading contourpy-1.4.0-cp312-cp312-win_amd64.whl.metadata (3.8 kB)
Collecting cycler>=0.10 (from matplotlib)
  Downloading cycler-0.12.1-py3-none-any.whl.metadata (3.8 kB)
Collecting fonttools>=4.28.2 (from matplotlib)
  Downloading fonttools-4.69.1-cp312-cp312-win_amd64.whl.metadata (150 kB)
Collecting kiwisolver>=1.3.1 (from matplotlib)
  Downloading kiwisolver-1.5.1-cp312-cp312-win_amd64.whl.metadata (5.2 kB)
Requirement already satisfied: numpy>=1.25 in b:\mlse\judgebreakpoint\.venv\lib\site-packages (from matplotlib) (2.5.5)
Requirement already satisfied: packaging>=20.0 in b:\mlse\judgebreakpoint\.venv\lib\site-packages (from matplotlib) (26.4)
Collecting pillow>=9 (from matplotlib)
  Downloading pillow-13.0.0-cp312-cp312-win_amd64.whl.metadata (9.3 kB)
Collecting pyparsing>=3 (from matplotlib)
  Downloading pyparsing-3.3.3-py3-none-any.whl.metadata (5.9 kB)
Requirement already satisfied: python-dateutil>=2.7 in b:\mlse\judgebreakpoint\.venv\lib\site-packages (from matplotlib) (4.0.0)
Requirement already satisfied: tzdata in b:\mlse\judgebreakpoint\.venv\lib\site-packages (from python-dateutil>=2.7->matplotlib) (2026.6)
Downloading matplotlib-3.11.2-cp312-cp312-win_amd64.whl (9.3 MB)
   ---------------------------------------- 9.3/9.3 MB 10.0 MB/s eta 0:00:00
Downloading psutil-7.2.2-cp37-abi3-win_amd64.whl (137 kB)
Downloading contourpy-1.4.0-cp312-cp312-win_amd64.whl (234 kB)
Downloading cycler-0.12.1-py3-none-any.whl (8.3 kB)
Downloading fonttools-4.69.1-cp312-cp312-win_amd64.whl (3.0 MB)
   ---------------------------------------- 3.0/3.0 MB 8.7 MB/s eta 0:00:00
Downloading kiwisolver-1.5.1-cp312-cp312-win_amd64.whl (70 kB)
Downloading pillow-13.0.0-cp312-cp312-win_amd64.whl (7.3 MB)
   ---------------------------------------- 7.3/7.3 MB 10.0 MB/s eta 0:00:00
Downloading pyparsing-3.3.3-py3-none-any.whl (126 kB)
Installing collected packages: pyparsing, psutil, pillow, kiwisolver, fonttools, cycler, contourpy, matplotlib
Successfully installed contourpy-1.4.0 cycler-0.12.1 fonttools-4.69.1 kiwisolver-1.5.1 matplotlib-3.11.2 pillow-13.0.0 psutil-7.2.2 pyparsing-3.3.3

[notice] A new release of pip is available: 25.0.1 -> 26.3
[notice] To update, run: B:\MLSE\JudgeBreakPoint\.venv\Scripts\python.exe -m pip install --upgrade pip
```

### C02

`.venv/Scripts/python.exe -m pytest tests/test_analysis_validation.py tests/test_analysis_statistics.py tests/test_analysis_breakpoint.py tests/test_analysis_reporting.py -q --junitxml=docs/task02/interim_tests.xml`

Exit 0; elapsed 56.474s; start 2026-11-28T06:31:02.403051+00:00

```text
...............................................                          [100%]
47 passed in 52.44s
```

### C03

`.venv/Scripts/python.exe -m pytest tests/test_analysis_validation.py tests/test_analysis_statistics.py tests/test_analysis_breakpoint.py tests/test_analysis_reporting.py -q --junitxml=docs/task02/interim_tests.xml`

Exit 0; elapsed 36.072s; start 2026-11-28T06:32:56.928423+00:00

```text
................................................                         [100%]
48 passed in 32.70s
```

### C04

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/demo_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/demo_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/demo_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/demo_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/demo_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/demo_inputs/condition.json --output-dir docs/task02/synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5`

Exit 0; elapsed 15.286s; start 2026-11-28T06:33:45.044383+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\synthetic_demo; rows=160; synthetic=True; prior snapshot=None
```

### C05

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/ordered_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/ordered_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/ordered_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/ordered_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/ordered_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/ordered_inputs/condition.json --output-dir docs/task02/ordered_synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5`

Exit 0; elapsed 23.399s; start 2026-11-28T06:34:19.129786+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\ordered_synthetic_demo; rows=80; synthetic=True; prior snapshot=None
```

### C06

`.venv/Scripts/python.exe -B docs/task02/benchmark_analysis.py --repetitions 20`

Exit 0; elapsed 80.954s; start 2026-11-28T06:34:18.606903+00:00

```text
SYNTHETIC ANALYSIS BENCHMARK: 100 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-063cbe40f5d146e2982a26829baee93c\100\synthetic_analysis; rows=100; synthetic=True; prior snapshot=None
{"records": 100, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.01767719999770634, "validation": 0.03718990000197664, "statistical_calculation": 7.433156199986115, "plot_generation": 13.08741320000263, "total_analysis_before_publication": 21.248627099994337, "total_wall_clock_analysis": 21.298467799992068}, "peak_process_memory_bytes": 356392960, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2311264, "input_bytes": 215504, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 1000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-063cbe40f5d146e2982a26829baee93c\1000\synthetic_analysis; rows=1000; synthetic=True; prior snapshot=None
{"records": 1000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.06805319999693893, "validation": 0.12884049999411218, "statistical_calculation": 2.8858520000067074, "plot_generation": 5.457791900000302, "total_analysis_before_publication": 8.729056500014849, "total_wall_clock_analysis": 8.74953679999453}, "peak_process_memory_bytes": 348381184, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2711653, "input_bytes": 2157700, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 10000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-063cbe40f5d146e2982a26829baee93c\10000\synthetic_analysis; rows=10000; synthetic=True; prior snapshot=None
{"records": 10000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.3845046999922488, "validation": 0.9015235000115354, "statistical_calculation": 3.8311120999860577, "plot_generation": 6.478362599998945, "total_analysis_before_publication": 11.789511100010714, "total_wall_clock_analysis": 11.845186800026568}, "peak_process_memory_bytes": 424030208, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2382478, "input_bytes": 21577000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 50000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-063cbe40f5d146e2982a26829baee93c\50000\synthetic_analysis; rows=50000; synthetic=True; prior snapshot=None
{"records": 50000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 2.1412630999984685, "validation": 4.435944600001676, "statistical_calculation": 15.995170600013807, "plot_generation": 8.440473499998916, "total_analysis_before_publication": 31.343125799990958, "total_wall_clock_analysis": 31.574624000000767}, "peak_process_memory_bytes": 825143296, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2386474, "input_bytes": 107885000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
```

### C07

`.venv/Scripts/python.exe -m pytest -q --junitxml=docs/task02/regression_tests.xml`

Exit 0; elapsed 33.824s; start 2026-11-28T06:36:52.825326+00:00

```text
........................................................................ [ 48%]
........................................................................ [ 96%]
.....                                                                    [100%]
149 passed in 30.35s
```

### C08

`.venv/Scripts/python.exe -m pip check`

Exit 0; elapsed 2.598s; start 2026-11-28T06:37:44.187115+00:00

```text
No broken requirements found.
```

### C09

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/ordered_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/ordered_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/ordered_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/ordered_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/ordered_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/ordered_inputs/condition.json --output-dir docs/task02/ordered_synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5 --overwrite --allow-replace`

Exit 0; elapsed 7.008s; start 2026-11-28T06:38:35.583521+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\ordered_synthetic_demo; rows=80; synthetic=True; prior snapshot=B:\MLSE\JudgeBreakPoint\docs\task02\ordered_synthetic_demo.previous-d8e52996af844b5380dfc017881d1f50
```

### C10

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/demo_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/demo_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/demo_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/demo_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/demo_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/demo_inputs/condition.json --output-dir docs/task02/synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5 --overwrite --allow-replace`

Exit 0; elapsed 7.049s; start 2026-11-28T06:38:36.152280+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\synthetic_demo; rows=160; synthetic=True; prior snapshot=B:\MLSE\JudgeBreakPoint\docs\task02\synthetic_demo.previous-6e6600e31e5f4509a37e03ab407437b2
```

### C11

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --output-dir docs/task02/real_input_unavailable --no-figures`

Exit 2; elapsed 0.325s; start 2026-11-28T06:39:38.536624+00:00

```text
Analysis unavailable/failed: ContractError; inspect manifest and validation summary.
```

### C12

`.venv/Scripts/python.exe -B docs/task02/benchmark_analysis.py --repetitions 20 --report-dir docs/task02/scalability/final`

Exit 0; elapsed 59.835s; start 2026-11-28T06:38:57.221888+00:00

```text
SYNTHETIC ANALYSIS BENCHMARK: 100 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-35d0611caec3448b8cc92ecd825edc95\100\synthetic_analysis; rows=100; synthetic=True; prior snapshot=None
{"records": 100, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.004599200008669868, "validation": 0.013783900009002537, "statistical_calculation": 1.410056099994108, "plot_generation": 5.041958700021496, "total_analysis_before_publication": 6.625815000006696, "total_wall_clock_analysis": 6.635534300003201}, "peak_process_memory_bytes": 322392064, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2288285, "input_bytes": 215504, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 1000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-35d0611caec3448b8cc92ecd825edc95\1000\synthetic_analysis; rows=1000; synthetic=True; prior snapshot=None
{"records": 1000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.03977800000575371, "validation": 0.07494099999894388, "statistical_calculation": 1.788131900015287, "plot_generation": 5.198848900006851, "total_analysis_before_publication": 7.223324499995215, "total_wall_clock_analysis": 7.234464399982244}, "peak_process_memory_bytes": 365682688, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2689160, "input_bytes": 2157700, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 10000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-35d0611caec3448b8cc92ecd825edc95\10000\synthetic_analysis; rows=10000; synthetic=True; prior snapshot=None
{"records": 10000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.37924979999661446, "validation": 0.8295757000159938, "statistical_calculation": 3.5141546000086237, "plot_generation": 5.858371799986344, "total_analysis_before_publication": 10.768965200026287, "total_wall_clock_analysis": 10.826752900000429}, "peak_process_memory_bytes": 425050112, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2359426, "input_bytes": 21577000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 50000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-35d0611caec3448b8cc92ecd825edc95\50000\synthetic_analysis; rows=50000; synthetic=True; prior snapshot=None
{"records": 50000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 2.04809500000556, "validation": 4.3311631999968085, "statistical_calculation": 14.44979980000062, "plot_generation": 8.146787100005895, "total_analysis_before_publication": 29.308222999999998, "total_wall_clock_analysis": 29.541709100012667}, "peak_process_memory_bytes": 829517824, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2363225, "input_bytes": 107885000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
```

### C13

`.venv/Scripts/python.exe -m pytest -q --junitxml=docs/task02/regression_tests.xml`

Exit 0; elapsed 24.282s; start 2026-11-28T06:44:15.692190+00:00

```text
........................................................................ [ 48%]
........................................................................ [ 96%]
.....                                                                    [100%]
149 passed in 20.91s
```

### C14

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/demo_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/demo_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/demo_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/demo_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/demo_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/demo_inputs/condition.json --output-dir docs/task02/synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5 --overwrite --allow-replace`

Exit 0; elapsed 7.459s; start 2026-11-28T06:46:16.962917+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\synthetic_demo; rows=160; synthetic=True; prior snapshot=B:\MLSE\JudgeBreakPoint\docs\task02\synthetic_demo.previous-103ec605ec4543b488a567e93538edca
```

### C15

`.venv/Scripts/python.exe -B Scripts/analyze_results.py --input tests/fixtures/synthetic/ordered_inputs/merged.jsonl --reconciliation tests/fixtures/synthetic/ordered_inputs/reconciliation.json --candidate-outputs tests/fixtures/synthetic/ordered_inputs/candidate.jsonl --judge-outputs tests/fixtures/synthetic/ordered_inputs/judge.jsonl --similarity-outputs tests/fixtures/synthetic/ordered_inputs/similarity.jsonl --condition-spec tests/fixtures/synthetic/ordered_inputs/condition.json --output-dir docs/task02/ordered_synthetic_demo --synthetic --bootstrap-repetitions 100 --min-samples 5 --overwrite --allow-replace`

Exit 0; elapsed 7.234s; start 2026-11-28T06:46:18.291315+00:00

```text
Analysis published: B:\MLSE\JudgeBreakPoint\docs\task02\ordered_synthetic_demo; rows=80; synthetic=True; prior snapshot=B:\MLSE\JudgeBreakPoint\docs\task02\ordered_synthetic_demo.previous-25046f89444040a884efa81a319ce46f
```

### C16

`.venv/Scripts/python.exe -B docs/task02/benchmark_analysis.py --repetitions 20 --report-dir docs/task02/scalability/verified`

Exit 0; elapsed 62.118s; start 2026-11-28T06:46:28.632113+00:00

```text
SYNTHETIC ANALYSIS BENCHMARK: 100 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-aff6347b79bf4f61a0d9f3c36bdbe4e8\100\synthetic_analysis; rows=100; synthetic=True; prior snapshot=None
{"records": 100, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.007122800016077235, "validation": 0.014344199997140095, "statistical_calculation": 1.3823961000016425, "plot_generation": 5.3624534999835305, "total_analysis_before_publication": 6.877972899994347, "total_wall_clock_analysis": 6.887490500026615}, "peak_process_memory_bytes": 338202624, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2288885, "input_bytes": 215504, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 1000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-aff6347b79bf4f61a0d9f3c36bdbe4e8\1000\synthetic_analysis; rows=1000; synthetic=True; prior snapshot=None
{"records": 1000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.03616609997698106, "validation": 0.07319369999459013, "statistical_calculation": 1.4412157000042498, "plot_generation": 5.216652299975976, "total_analysis_before_publication": 6.902264799980912, "total_wall_clock_analysis": 6.918825599976117}, "peak_process_memory_bytes": 348303360, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2689771, "input_bytes": 2157700, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 10000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-aff6347b79bf4f61a0d9f3c36bdbe4e8\10000\synthetic_analysis; rows=10000; synthetic=True; prior snapshot=None
{"records": 10000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 0.396328300004825, "validation": 0.8526123000192456, "statistical_calculation": 3.5901832999952603, "plot_generation": 5.803693299996667, "total_analysis_before_publication": 10.800161499995738, "total_wall_clock_analysis": 10.841625100001693}, "peak_process_memory_bytes": 424861696, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2360046, "input_bytes": 21577000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
SYNTHETIC ANALYSIS BENCHMARK: 50000 merged records
Analysis published: B:\MLSE\JudgeBreakPoint\.local-tmp\task02-synthetic-benchmark-aff6347b79bf4f61a0d9f3c36bdbe4e8\50000\synthetic_analysis; rows=50000; synthetic=True; prior snapshot=None
{"records": 50000, "synthetic": true, "bootstrap_repetitions": 20, "timings_seconds": {"input_parsing": 2.067504700011341, "validation": 4.479347600019537, "statistical_calculation": 16.661819900007686, "plot_generation": 8.317431100003887, "total_analysis_before_publication": 31.841886800015345, "total_wall_clock_analysis": 32.0637410999916}, "peak_process_memory_bytes": 829685760, "memory_measurement": "Windows process lifetime peak working set (includes imports); excludes fixture-generation parent", "output_bytes": 2363858, "input_bytes": 107885000, "figure_counts": {"GENERATED": 17, "SKIPPED": 1}, "interpretation": "Synthetic local analysis workload only; not Groq/Sheshnag/completion throughput."}
```


The missing-real-input command is an expected nonzero (2) verification, not a passed experiment. Outer PowerShell status can differ from the nested recorded native command; use the recorded subprocess exit. build_reports.py renders the fourteen docs from actual evidence. prepare_review_archive.py performs final preservation/source/data checks, constructs a strictly selected external ZIP, scans names/text and validates ZIP CRC/openability. Its machine-readable verification and final archive digest are outside the ZIP to avoid a self-hash cycle. No user files are deleted.
