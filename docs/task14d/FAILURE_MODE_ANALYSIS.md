# Where things break and why

| Observation | Confirmed evidence / explanation | Alternatives and mitigation |
|---|---|---|
| High cosine can accompany an intended contradiction/unsupported addition | Case studies retain actual text, J/S/D and rationale; shared vocabulary is not entailment | Intended categories remain unreviewed outside the human subset. Inspect narrative evidence and genuine H rather than declare cosine accuracy |
| High J with lower S / saturation | Sheshnag cumulative29/50 J=1, original scores also saturate; actual distribution/threshold curves retained | Easy cases, verbose references, same-model bias or rubric calibration may contribute; self-preference is NOT causally established |
| Humans differ | Six items exceed the predeclared tolerance; all original decisions retained | Do not average disputed cases as adjudication. Exclusion can bias MAE downward; obtain only the six genuine adjudications later |
| Cross-judge correlation differs from absolute agreement | Matched100 original /107 controlled answer groups, MAE and paired delta intervals | Narrow score range can give unstable/undefined correlation; do not equate rank association with correctness |
| Concise/verbose/unsupported transformations receive different penalties | Case-matched controlled score/penalty tables preserve denominators | Source categories and draft references are unvalidated intentions; verbosity is not intrinsically quality |
| Batch throughput is nonmonotonic; memory grows | Fixed-input repeated GPU observations and encode-call latency are measured | Padding, CPU/transfer overhead, clocks and allocator history may explain differences; no occupancy profile or universal optimum claimed |
| FP16 changes numbers | Actual maximum cosine deviation0.00044131; tested D0.2 decisions unchanged | Near-cutoff or other inputs can flip. Keep FP32 for accepted science; declare tolerance before adopting FP16 |
| Full similarity matrix wastes pair outputs | B² versus B output storage and bounded kernel timings | Launch/BLAS constants matter at small sizes; encoding may dominate whole workload |
| CPU thread sensitivity | New four-thread matched protocol differs from historical ten-thread observations | No new thread sweep; do not attribute historical/new differences solely to GPU improvements |
| Full-state persistence becomes costly | Five same-input variant pairs retain full publication costs and durability | Scheduling/journal changes are bundled, so do not attribute whole speedup to SQLite alone |
| Deep OFFSET remains costly | Warm latency and EXPLAIN plans by size/depth are preserved | Covering index/rowid-first payload access reduce work; OFFSET/count still scan. No cold-cache/SLO guarantee |
| Remote execution dominates | Stage B1408.297s versus25.25s full local semantic phase | Quota/checkpoint breakdown unavailable; Amdahl fixed-schedule upper bound is about1.018x even for zero semantic time |
| Model load failure | Historical Gemma load failure preserved; no retry/probe during this task | Runtime/model compatibility/provenance imperfect; do not fabricate availability or institutional permission |
| Unknown Qwen transport outcome | One historical reservation remains unresolved and unretried | An empty listing is not proof of nonexecution; require positive reconciliation before any future retry |
| Largest simulated plan incomplete |49998 plan bounded/partial;9999 fully completed | Checkpoint/result validation and persistence growth remain bottlenecks; never relabel simulated or partial counts as hosted inference |

No single scientifically validated breakpoint is inferred. Correlated variants, authored convenience sources, disputed labels, unverified model provenance and unreviewed full-corpus references remain threats. See actual case studies and statistical methods for causal/inferential limits.
