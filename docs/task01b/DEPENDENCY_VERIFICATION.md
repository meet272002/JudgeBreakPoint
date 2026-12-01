# Dependency verification

Audit/remediation timestamp: 2026-11-28T11:33:28.014922+05:30 (Asia/Calcutta). Baseline: main at `21b3a3b316eff34da4c7daf96bd0ab46b8013c92`.

TASK01B only. TASK01 artifacts are preserved. No live completions, dataset regeneration, model weights, remote deployment, push or TASK02 analysis. Tests use synthetic controls and mocked clients.

| Module | Fresh-process result | Measured seconds | Version |
| --- | --- | --- | --- |
| datasets | 0 | 44.01330419999431 | 4.8.5 |
| groq | 0 | 4.463968299998669 | 1.7.0 |
| dotenv | 0 | 0.16664169999421574 | 1.2.4 |
| torch | 0 | 6.135220600001048 | 2.10.0+cpu |
| sentence_transformers | 0 | 90.0718293999962 | 5.7.0 |

Isolated pip check exit: 0. Output: `No broken requirements found.`. Full commands/install resolution output are retained in commands.jsonl; dependency_installation.json records pip's package metadata and public download URLs. Only public package-distribution traffic occurred, with no research data or credentials transmitted.

requirements.txt declares five runtime dependencies; requirements-dev.txt adds pytest. requirements-lock-windows-cpu.txt freezes the verified installed distributions and explicit CPU torch version, including transitive dependencies. It is a tested-environment snapshot, not a second clean-room rebuild or hash-locked supply-chain archive. Python/PyTorch platform index setup remains separate in README. The misspelled empty requirenment.txt was retained unchanged and explicitly deprecated rather than silently deleted.

No unrelated torchvision, torchaudio or Streamlit was installed. The global conflicts remain untouched but do not enter the project venv. Import probes run in fresh processes with offline flags. These timings include first process/module initialization with OS caches in an uncontrolled state; they are not model load/inference or system throughput benchmarks. The exact TASK01 global timeout cause is not proven. Sentence Transformers took 90.07 seconds in this isolated fresh-process probe: it succeeds within the new 120-second verification budget but would still exceed the old 60-second budget. Cold import latency remains a limitation, not a measured performance improvement. Lazy imports remove this cost from help/module entry points. No model was instantiated by imports/help.
