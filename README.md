# JudgeBreakPoint

### LLM-as-a-Judge Reliability and Scalable Evaluation Systems

**DS635 — ML Systems Engineering | Dhirubhai Ambani University**

## 1. Problem Statement & Motivation

Evaluating the quality of LLM-generated answers manually is expensive and difficult to scale. Automatic evaluation methods such as LLM-as-a-Judge and semantic similarity offer scalable alternatives, but they do not necessarily measure answer quality in the same way.

A semantically similar answer may contain factual errors, while an LLM judge may assign an inappropriate score. Furthermore, large-scale evaluation introduces computational challenges involving inference latency, throughput, memory, and reliable experiment recovery.

**JudgeBreakPoint investigates two fundamental questions:**

- **Evaluation Reliability:** How closely do automatic evaluation methods agree with human assessments, and under what conditions do they exhibit limitations?
- **Systems Efficiency:** How do batching, hardware acceleration, numerical precision, and execution strategies affect evaluation performance?

## 2. Experimental Setup

### Evaluation Pipeline

```mermaid
flowchart TD
    A[Narrative and Question] --> B[Candidate LLM]
    B --> C[Generated Answer]
    D[Controlled Answer Variations] --> E[Evaluation]
    C --> E
    E --> F[LLM Judge]
    E --> G[MPNet Semantic Similarity]
    E --> H[Human Assessment - Selected Subset]
    F --> I[Statistical Analysis]
    G --> I
    H --> I
    I --> J[Results and Trade-offs]
```

### Dataset and Models

| Component | Configuration |
|---|---|
| Dataset | AUTHORED_V1 — AI-assisted fictional narratives |
| Narrative cases | 50 across 25 families |
| Controlled answer variants | 109 across 10 categories |
| Candidate models | GPT-OSS 20B, Qwen 27B, Llama 3.2 3B |
| Judge models | GPT-OSS 120B, Qwen 27B, Llama 3.2 3B |
| Embedding model | all-mpnet-base-v2, 768 dimensions, pinned revision |
| Hosted inference | Groq and Sheshnag |
| Benchmark hardware | Intel i7-13620H, NVIDIA RTX 4050 Laptop GPU (6 GB) |
| Human validation | 48 examples, two independent owner-attested reviewers |

### Experimental Design

| Experiment | Baseline | Varied | Held Fixed | Measured |
|---|---|---|---|---|
| Judge comparison | GPT-OSS 120B | Judge configuration | Answers, references, rubric | Scores, agreement |
| Answer discrimination | Reference-equivalent answer | Answer transformations | Narrative, question, judge | Score sensitivity |
| Semantic evaluation | MPNet similarity | Disagreement threshold, cohort | Embedding revision, responses | Flagged evaluations |
| Human validation | Human assessment | Automatic evaluator | Examples, rubric | MAE, RMSE |
| CPU/GPU | CPU FP32 | Hardware | Model, inputs, precision | Speedup, throughput |
| GPU batching | Batch size 1 | 1, 4, 8, 16, 32, 64 | Model, hardware, inputs | Throughput, memory, latency |
| Precision | FP32 | FP16 | Model, inputs, hardware | Speed, numerical deviation |
| Similarity computation | Full matrix | Paired cosine | Normalized tensors | Runtime, memory |
| Durable execution | Full-state persistence | Incremental persistence and scheduling | Workload, durability | Runtime, recovery |
| Pipeline scalability | Smaller workloads | Simulated workload size | Deterministic fixtures | Throughput, memory |
| Database retrieval | Unindexed query | Indexing, size, pagination | Query, payload, cache conditions | Retrieval latency |
| Distributed inference | Initial smoke | Execution stages | Frozen references and rubric | Actual throughput, tokens, failures |

Primary local performance benchmarks use five measured repetitions per configuration or paired comparison. The isolated database experiment uses 15 warm-cache measurements per condition.

Scientific uncertainty is estimated using 2,000 narrative-family cluster bootstrap resamples. Hosted requests generally have one realized response per logical request.

[Detailed Experimental Design](docs/task14d/EXPERIMENTAL_DESIGN.md) · [Statistical Methods](docs/task14d/STATISTICAL_METHODS.md)

### Evaluation Metrics

Let J represent the judge score, C the cosine similarity, S the normalized semantic similarity, and H the human assessment.

$$
C=\frac{\mathbf{a}\cdot\mathbf{b}}{\|\mathbf{a}\|\|\mathbf{b}\|}, \qquad S=\frac{C+1}{2}
$$

$$
D=|J-S|
$$

$$
E_J=|J-H|,\qquad E_S=|S-H|
$$

- **Disagreement (D):** Difference between automatic evaluators.
- **Human-relative error (E):** Difference from independent human assessment.
- **MAE/RMSE:** Aggregate evaluation error.
- **Pearson/Spearman:** Linear and rank association.
- **Throughput:** Completed work per unit time.
- **Speedup:** Baseline runtime divided by optimized runtime.

Disagreement is a signal for investigation, not proof of judge failure.

## 3. Key Findings & Trade-offs

### 3.1 LLM Judges vs. Semantic Similarity

All three evaluated judge configurations achieve lower observed mean absolute error than semantic similarity on their respective resolved representative human-reviewed subsets.

| Evaluator | Judge MAE ↓ | Semantic MAE ↓ | MAE Reduction |
|---|---:|---:|---:|
| GPT-OSS 120B | 0.0763 | 0.1965 | 61.2% |
| Qwen 27B | 0.1279 | 0.1965 | 34.9% |
| Llama 3.2 3B | 0.0693 | 0.1868 | 62.9% |

![Human validation](docs/task14d/figures/14_human_validation.png)

Human validation consists of 96 assessments across 48 examples, with quadratic weighted kappa of **0.88**. Of these examples, 42 have reviewer consensus and six remain disputed.

**Insight:** Rubric-based judges capture contextual answer quality more effectively than semantic similarity on the reviewed subsets. Different sample sizes and inputs prevent a universal ranking of the three judges.

### 3.2 Judge Behaviour and Semantic Limitations

An actual controlled answer containing a factual error received:

| Metric | Value |
|---|---:|
| Semantic similarity | 0.8992 |
| Qwen judge score | 0.0000 |
| Human consensus score | 0.3125 |

This demonstrates that semantic resemblance does not guarantee factual correctness.

The original Groq experiment also exhibits score saturation, with **80% of judgments receiving a perfect score**.

![Controlled answer variations](docs/task14d/figures/12_controlled_categories.png)

| Cohort | Pearson | Spearman | Cross-judge MAE |
|---|---:|---:|---:|
| Original answers | 0.738 | 0.377 | 0.0237 |
| Controlled answers | 0.923 | 0.912 | 0.1116 |

**Insight:** Strong correlation does not imply equal scores or factual correctness. Judges respond differently to concise answers, unsupported additions, and other answer transformations.

![Disagreement threshold sensitivity](docs/task14d/figures/11_disagreement_flags.png)

Increasing the disagreement threshold reduces manual review workload, but does not establish a reliable judge-error classifier.

### 3.3 GPU Acceleration and Batch-Size Trade-off

The matched CPU/GPU experiment achieves a mean local speedup of **41.94×** over five paired repetitions, with a 95% confidence interval of **[39.97, 43.92]**.

![GPU batch throughput](docs/task14d/figures/01_gpu_batch_throughput.png)

![GPU batch memory](docs/task14d/figures/02_gpu_batch_memory.png)

| Batch Size | Mean Throughput (pairs/s) | Allocated Memory (MiB) |
|---:|---:|---:|
| 1 | 24.75 | 450.6 |
| 4 | 34.66 | 520.9 |
| 8 | 48.11 | 613.9 |
| 16 | 47.40 | 798.8 |
| 32 | 46.50 | 1,170.0 |
| 64 | 48.45 | 1,422.7 |

**Insight:** Batch size 8 provides approximately 99.3% of batch 64's mean throughput while using approximately 57% less allocated memory. Larger batches do not necessarily produce proportional throughput improvements.

### 3.4 Numerical Precision and Algorithmic Efficiency

![Precision trade-off](docs/task14d/figures/04_precision.png)

| Configuration | Observed Result |
|---|---|
| FP16, batch 32 | 2.32× mean paired speedup |
| FP16, batch 64 | 2.47× mean paired speedup |
| Maximum cosine deviation | 0.00044131 |
| Changed decisions at D > 0.20 | 0 across the same 200 tested decisions per repetition |

FP16 improves performance and reduces allocated memory, but small numerical deviations may affect near-threshold decisions on other inputs.

Paired cosine computation also eliminates unnecessary cross-pair comparisons:

| Method | Time Complexity | Output Storage |
|---|---|---|
| Full similarity matrix | O(n²d) | O(n²) |
| Paired cosine | O(nd) | O(n) |

At 1,024 pairs, the measured mean CPU tensor-kernel runtime decreases from 31.991 ms to 1.336 ms. This excludes transformer encoding.

### 3.5 Durable Execution and Scalability

![Checkpoint optimization](docs/task14d/figures/08_checkpoint.png)

Incremental persistence and scheduler optimization achieve:

- **1.991×** mean paired execution speedup.
- **57.17%** mean paired checkpoint publication-time reduction.
- Preserved durability requirements.

![Pipeline scalability](docs/task14d/figures/06_pipeline_runtime.png)

| Experimental Evidence | Completed Scope |
|---|---:|
| Actual hosted completions | 617 |
| Actual judge evaluations | 467 |
| Sheshnag completions, included above | 100 |
| Largest completed simulation | 9,999 completions |
| Synthetic database benchmark | 50,000 records |

Database optimization reduces historical median deep-page retrieval latency from 206.44 ms to 71.99 ms, a **2.87×** improvement from combined query and indexing changes.

Actual inference, simulated execution, and synthetic database workloads are reported separately.

### 3.6 Whole-System Bottleneck Analysis

![Whole-system bottlenecks](docs/task14d/figures/16_bottlenecks.png)

In Sheshnag Stage B:

| Component | Measured Time |
|---|---:|
| Total execution | 1,408.297 s |
| Local semantic processing | 25.250 s |
| Semantic processing fraction | 1.79% |

Using Amdahl's law:

$$
Speedup=\frac{1}{(1-p)+p/s}
$$

Even eliminating the entire local semantic phase yields an optimistic sequential speedup of approximately **1.0183×**, assuming the remaining execution schedule is unchanged.

**Insight:** A 41.94× local acceleration does not translate into equivalent end-to-end acceleration when remote execution dominates.

[All Research Figures](docs/task14d/figures) · [Detailed Findings](docs/task14d/TRADEOFF_FINDINGS.md)

## 4. Where Things Break, Recommendations & Limitations

| Observed Limitation | Explanation |
|---|---|
| High semantic similarity for incorrect answers | Semantic proximity is not factual entailment. |
| Judge-score saturation | Maximum scores limit discrimination between answers. |
| Different penalties across judges | Evaluation behaviour depends on judge configuration and answer characteristics. |
| GPU throughput plateau | Memory pressure and execution overhead can limit batching benefits. |
| FP16 numerical deviation | Reduced precision may affect near-threshold decisions. |
| Full similarity matrix | Unnecessary quadratic computation and output storage. |
| Remote model-load failures | Model availability and runtime compatibility; exact worker-side cause unverified. |
| Incomplete large workloads | Practical execution and resource constraints. |

### Recommendations

- Use rubric-based evaluation supported by independent human assessments.
- Treat semantic disagreement as a review signal rather than confirmed judge failure.
- Select batch sizes according to throughput, latency, and memory requirements.
- Retain FP32 for accepted scientific evaluation; validate FP16 before adoption.
- Use paired cosine computation and incremental durable execution.
- Prioritize dominant whole-system bottlenecks rather than isolated speedups.

### Limitations

The dataset is an authored convenience sample. Human validation covers a limited subset, with six unresolved disputes. Hosted model provenance and remote hardware are not fully verified. Sheshnag uses the same candidate and judge model, introducing potential self-preference.

The original target of 50,000 actual hosted completions remains unmet.

**Scientifically validated judge-reliability breakpoint: NOT_ESTABLISHED.**

[Failure Mode Analysis](docs/task14d/FAILURE_MODE_ANALYSIS.md) · [Recommendations](docs/task14d/RECOMMENDATIONS.md) · [Threats to Validity](docs/task14d/THREATS_TO_VALIDITY.md)

## 5. Reproducibility & Demonstration

### Setup

```bash
git clone https://github.com/meet272002/JudgeBreakPoint.git
cd JudgeBreakPoint
```

Use the prepared Python environment or follow the [Deployment Guide](docs/task10/DEPLOYMENT_GUIDE.md) to configure the required dependencies.

### Regenerate the Main Result

From the repository root in Windows CMD:

```cmd
Reproduce-Main-Results.cmd
```

To regenerate all 18 research figure pairs in a separate directory:

```cmd
Reproduce-Main-Results.cmd --mode full --output .local-tmp\faculty-reproduction
```

Alternatively, using a compatible Python environment:

```bash
python -B -m Scripts.reproduce_main_results --mode full --output .local-tmp/faculty-reproduction
```

The reproduction workflow verifies 31 frozen input artifacts, reconciles experimental records, incorporates preserved human assessments, recalculates statistics, and regenerates research figures.

| Verification | Recorded Result |
|---|---|
| Quick reproduction | Approximately 4 seconds |
| Full reproduction | Approximately 13 seconds |
| Deterministic output hashes | Matching |
| New hosted inference calls | 0 |
| New embedding computations | 0 |
| Reported backend regression | 513 passed, 1 CUDA skip |

No API credentials, GPU, or embedding model weights are required for downstream reproduction once the environment is prepared.

This regenerates analysis from preserved actual experimental evidence; it does not repeat hosted inference or hardware benchmarks. Isolated release verification reused existing dependencies rather than a fresh installation.

### Interactive Dashboard

```cmd
Start-Final-Demo.cmd
```

Open **http://127.0.0.1:8784**.

The read-only dashboard supports experiment selection, judge comparisons, disagreement-threshold adjustment, response inspection, and historical performance exploration.

Latest scoped human-validation results are available through the regenerated main result and TASK14D reports rather than the historical dashboard status cards.

### Research Evidence

| Resource | Description |
|---|---|
| [Dataset](benchmarks/authored_v1) | Frozen narrative benchmark |
| [Experimental Outputs](experiment_runs) | Preserved inference and evaluation results |
| [Main Result](docs/task14d/MAIN_RESULT.md) | Primary scientific finding |
| [Human Validation](docs/task14d/HUMAN_VALIDATION/HUMAN_VALIDATION_REPORT.md) | Independent assessment results |
| [Research Figures](docs/task14d/figures) | Experimental trade-off curves |
| [Reproducibility Report](docs/task14d/REPRODUCIBILITY_REPORT.md) | Execution and verification evidence |
| [Master Evidence Index](docs/task14d/MASTER_EVIDENCE_INDEX.md) | Supporting experimental artifacts |

---

**Conclusion:** JudgeBreakPoint demonstrates the importance of human-validated automatic evaluation, controlled performance experiments, and whole-system optimization. Rubric-based LLM judges outperform semantic similarity on the reviewed subsets, while systems experiments reveal measurable efficiency trade-offs and dominant remote execution bottlenecks.
