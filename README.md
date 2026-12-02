# JudgeBreakPoint

### An Experimental Study of LLM-as-a-Judge Reliability and Scalable Evaluation Systems

**Course:** DS635 — ML Systems Engineering  
**University:** Dhirubhai Ambani University

## 1. Problem Statement

Large Language Models (LLMs) are increasingly used to generate answers for narrative-based question-answering tasks. Evaluating the correctness, relevance, completeness, and overall quality of these answers manually is time-consuming and difficult to scale.

Automatic evaluation methods, such as LLM-as-a-Judge and embedding-based semantic similarity, offer scalable alternatives to human evaluation. However, these methods measure different aspects of answer quality and may produce conflicting assessments. A semantically similar answer may contain factual errors, while an LLM judge may assign an inappropriate score to an otherwise correct or incorrect response.

Furthermore, executing large numbers of evaluations introduces systems-engineering challenges, including inference latency, computational cost, memory consumption, batch processing, and reliable experiment recovery.

JudgeBreakPoint investigates the reliability and limitations of automatic answer evaluation while examining the computational trade-offs involved in building a scalable evaluation pipeline.

## 2. Context and Motivation

The project evaluates LLM-generated answers to narrative-based questions using three complementary assessment methods:

- **LLM-as-a-Judge:** Evaluates generated answers using a predefined quality rubric.
- **Semantic Similarity:** Compares generated answers with reference answers using MPNet embeddings and normalized cosine similarity.
- **Human Assessment:** Provides independently reviewed quality scores for a selected subset of answers.

The disagreement between an LLM judge and semantic similarity is used to identify examples requiring further investigation. Human assessments are used to examine whether these automatic evaluation scores reflect answer quality.

The project also investigates how hardware acceleration, batch size, numerical precision, checkpoint optimization, and distributed inference affect the efficiency and scalability of the evaluation pipeline.

### Research Questions

1. How reliably do LLM judges evaluate narrative-based answers?
2. How do LLM judges and semantic similarity respond to controlled answer variations?
3. How closely do automatic evaluation scores agree with independent human assessments?
4. Under what conditions do automatic evaluation methods exhibit limitations or disagreement?
5. How do computational configurations affect the throughput, resource consumption, and reliability of the evaluation pipeline?

### Research Objectives

The project combines two complementary objectives:

| Objective | Focus |
|---|---|
| Evaluation Reliability | Investigate the agreement, errors, and limitations of automatic answer evaluation using controlled experiments and human assessments. |
| Systems Efficiency | Measure and optimize evaluation performance through batching, CPU/GPU acceleration, durable checkpointing, and distributed inference. |

The term *JudgeBreakPoint* represents the investigation of conditions under which automatic judge reliability may deteriorate. Establishing a scientifically validated breakpoint requires sufficient independent evidence and is not assumed in advance.

## 3. Experimental Setup

### 3.1 Dataset

The experiments use `AUTHORED_V1`, a frozen AI-assisted authored benchmark consisting of fictional narrative-based question-answering cases.

| Dataset component | Count |
|---|---:|
| Narrative-question-reference cases | 50 |
| Narrative families | 25 |
| Controlled answer drafts | 109 |
| Unique controlled case-answer pairs | 108 |
| Controlled answer categories | 10 |
| Cases used for controlled variations | 12 |

The controlled answer variations include reference-equivalent, paraphrased, concise, verbose, partially correct, incomplete, contradictory, plausible incorrect reasoning, unsupported addition, and appropriate uncertainty categories.

These categories represent intended answer characteristics rather than independently established correctness labels. The full benchmark remains an authored convenience sample with scoped human validation.

Dataset: [AUTHORED_V1]
<!-- (  benchmarks/authored_v1) -->

### 3.2 Model Configuration

| Model | Role | Execution platform |
|---|---|---|
| `openai/gpt-oss-20b` | Candidate | Groq |
| `qwen/qwen3.8-27b` | Candidate and judge | Groq |
| `openai/gpt-oss-120b` | Judge | Groq |
| `llama3-2-3b-q4km` | Candidate and judge | Sheshnag |
| `sentence-transformers/all-mpnet-base-v2` | Semantic embedding | Local CPU/GPU |

The semantic embedding model uses 768-dimensional embeddings and the pinned revision:

`e8c3b32edf5434bc2275fc9bab85f82640a19130`

Hosted model configurations, prompts, output limits, response identities, and available provenance are preserved with the experimental artifacts.

### 3.3 Evaluation Pipeline

```mermaid
flowchart TD
    A[Narrative and Question] --> B[Candidate LLM]
    B --> C[Candidate Answer]
    D[Controlled Answer Variations] --> E[Answer Evaluation]
    C --> E
    E --> F[LLM Judge]
    E --> G[MPNet Semantic Similarity]
    E --> H[Human Assessment - Selected Subset]
    F --> I[Statistical Analysis]
    G --> I
    H --> I
    I --> J[Research Results and Trade-off Curves]
```

The evaluation pipeline compares rubric-based LLM judge scores with embedding-based semantic similarity and independent human assessments for selected examples.

Groq and Sheshnag provide actual hosted inference. Semantic embeddings are computed locally using CPU/GPU execution.

### 3.4 Experimental Design

The study consists of 12 documented experiments covering evaluation reliability, computational efficiency, and systems scalability.

| Experiment | Baseline | Varied | Held Fixed | Measured |
|---|---|---|---|---|
| E1: Judge comparison | GPT-OSS 120B judge | Qwen 27B judge configuration | Same 100 candidate answers, questions, references, rubric | Judge scores, agreement, correlation |
| E2: Controlled answer variations | Reference-equivalent answer | Ten intended answer categories | Narrative, question, reference, judge configuration | Category scores, score differences, disagreement |
| E3: Semantic evaluation | Pinned MPNet similarity | Answer, judge, cohort, disagreement threshold | Embedding revision, saved responses, normalization | Disagreement and threshold sensitivity |
| E4: CPU/GPU comparison | CPU FP32 | CPU versus CUDA | Same 20 pairs, model, batch size 16, precision | Runtime, throughput, numerical deviation |
| E5: GPU batching | Batch size 1 | Batch sizes 1–64 | Same 100 pairs, model, precision, hardware | Throughput, latency, memory |
| E6: Numerical precision | FP32 | FP16 | Same 100 pairs, model, hardware, batch sizes 32 and 64 | Runtime, memory, numerical fidelity |
| E7: Similarity computation | Full similarity matrix | Paired cosine computation and workload size | Identical normalized FP32 tensors, dimension 768 | Runtime, memory, numerical deviation |
| E8: Checkpoint optimization | Original full-state persistence and scheduler | Incremental durable persistence and optimized scheduling | Same 132 jobs, 99 simulated completions, durability guarantees | Runtime, throughput, recovery |
| E9: Pipeline scalability | Smaller simulated workloads | Workload size | Deterministic fixtures and harness conditions | Runtime, throughput, memory, completion coverage |
| E10: Database retrieval | Unindexed query | Indexing, database size, pagination depth | Fixed query, payload, page size and warm-cache conditions | Retrieval latency |
| E11: Distributed inference | Three-case Sheshnag smoke | Progressive execution stages | Primary Llama configuration, rubric and frozen references | Actual throughput, latency, tokens, failures |
| E12: Human validation | Independent human assessment | Automatic evaluator and judge configuration | Selected examples, narratives, rubric and consensus rule | MAE, RMSE, correlation, reviewer agreement |

Detailed experiment cards, measurement procedures, limitations, and raw evidence are available in the [Experimental Design](docs/task14d/EXPERIMENTAL_DESIGN.md).

The experiment cards reconstruct the recorded experimental design retrospectively. They do not constitute retroactive preregistration.

### 3.5 Hardware and Software Environment

The primary repeated local performance experiments use:

| Component | Configuration |
|---|---|
| CPU | Intel Core i7-13620H |
| GPU | NVIDIA RTX 4050 Laptop GPU, 6 GB VRAM |
| Framework | PyTorch 2.10 CPU/CUDA environments |
| Embedding model | all-mpnet-base-v2 |
| Embedding dimension | 768 |
| CPU threads | 4 |
| Interop threads | 1 |
| Numerical precision | FP32 and experimental FP16 |
| TF32 | Disabled during controlled performance comparisons |
| Database | SQLite |
| Hosted inference | Groq and Sheshnag |

The actual remote serving hardware and complete deployed model artifact revisions are not independently verified.

### 3.6 Scientific Evaluation Metrics

Let:

- J denote the overall LLM judge score.
- C denote the raw cosine similarity between candidate and reference embeddings.
- S denote normalized semantic similarity.
- H denote the independent human assessment score.

Cosine similarity:

$$
C=\frac{\mathbf{a}\cdot\mathbf{b}}{\|\mathbf{a}\|\|\mathbf{b}\|}
$$

Normalized semantic similarity:

$$
S=\frac{C+1}{2}
$$

Absolute disagreement:

$$
D=|J-S|
$$

Signed disagreement:

$$
d=J-S
$$

Human-relative evaluation errors:

$$
E_J=|J-H|,\qquad E_S=|S-H|
$$

Mean absolute error:

$$
MAE=\frac{1}{n}\sum_{i=1}^{n}|\hat{y}_i-H_i|
$$

Root mean squared error:

$$
RMSE=\sqrt{\frac{1}{n}\sum_{i=1}^{n}(\hat{y}_i-H_i)^2}
$$

Pearson correlation measures linear association, while Spearman correlation measures rank association.

Disagreement between automatic evaluators is treated as a signal for investigation, not as independently established judge error.

### 3.7 Systems Evaluation Metrics

| Metric | Definition |
|---|---|
| Runtime | Elapsed execution time within documented measurement boundaries |
| Throughput | Completed work per unit time |
| Speedup | Baseline runtime divided by alternative runtime |
| Latency | Time required to complete an operation |
| Memory usage | Measured system or GPU memory consumption |
| Numerical fidelity | Deviation from the FP32 numerical reference |
| Completion coverage | Successful work relative to the planned workload |

GPU measurements use synchronized timing. Model initialization, precision conversion, and warm-up are excluded from the primary measured execution intervals.

### 3.8 Human Validation

Two owner-attested independent reviewers evaluated 48 selected examples using a fixed four-dimensional rubric:

- Correctness
- Relevance
- Completeness
- Grounding

Each dimension uses the score scale `{0, 0.25, 0.5, 0.75, 1}`.

The individual human assessment score is:

$$
H=\frac{Correctness+Relevance+Completeness+Grounding}{4}
$$

Reviewer consensus requires agreement within the predefined tolerance of 0.25 for every dimension and agreement on reference support.

| Human evaluation component | Count |
|---|---:|
| Distinct reviewed examples | 48 |
| Independent reviewers | 2 |
| Reviewer-item assessments | 96 |
| Representative examples | 40 |
| Diagnostic examples | 8 |
| Resolved representative examples | 35 |
| Resolved diagnostic examples | 7 |
| Pending adjudication | 6 |

Disputed items are excluded from resolved human-error comparisons until genuine adjudication. Reviewer-mean consensus is not described as adjudicated ground truth.

Details: [Human Validation Rubric]
<!-- (docs/task14d/HUMAN_VALIDATION/RUBRIC.md) -->

### 3.9 Repetitions and Statistical Analysis

Primary local CPU/GPU, GPU batching, numerical precision, similarity-kernel, and checkpoint benchmarks use five measured repetitions per configuration or paired comparison.

The isolated database retrieval experiment uses 15 warm-cache measurements per configuration.

Performance statistics include mean, median, sample standard deviation, interquartile range, and Student-t 95% confidence intervals. Paired performance ratios are supplemented by bootstrap intervals.

Scientific uncertainty is estimated using narrative-family cluster bootstrap resampling with 2,000 resamples and seed 1435. Related observations remain grouped to account for dependencies between cases and controlled answer variations.

Hosted inference generally contains one realized response per logical request. Bootstrap resampling does not represent repeated hosted inference.

Detailed methodology: [Statistical Methods]
<!-- (docs/task14d/STATISTICAL_METHODS.md) -->

### 3.10 Experimental Workload Accounting

| Experimental cohort | Candidate generations | Judge evaluations | Actual hosted completions |
|---|---:|---:|---:|
| Original Groq experiment | 100 | 200 | 300 |
| Controlled Groq experiment | 0 | 217 | 217 |
| Sheshnag experiment | 50 | 50 | 100 |
| **Total** | **150** | **467** | **617** |

The controlled answer drafts are constructed inputs, not hosted candidate generations.

Additional systems evidence includes:

- 9,999 fully completed simulated inference completions.
- 50,000 synthetic database records.
- 96 human reviewer-item assessments across 48 distinct examples.

Actual hosted inference, simulated execution, synthetic database workloads, and human assessments are reported separately. Overlapping historical snapshots are not counted multiple times.

## 4. Key Findings and Trade-off Analysis

The experimental findings are divided into evaluation reliability, computational efficiency, and systems scalability. Actual hosted inference, local performance measurements, simulated execution, and synthetic database workloads are reported separately.

### 4.1 LLM Judge Reliability Against Human Assessments

The primary scientific finding is that all three evaluated LLM judge configurations exhibit lower observed mean absolute error (MAE) than normalized semantic similarity on their respective resolved representative subsets.

| Judge configuration | Evaluation rows | Judge MAE | Semantic MAE | Relative MAE reduction |
|---|---:|---:|---:|---:|
| GPT-OSS 120B | 26 | 0.0763 | 0.1965 | 61.2% |
| Qwen 27B | 26 | 0.1279 | 0.1965 | 34.9% |
| Llama 3.2 3B | 9 | 0.0693 | 0.1868 | 62.9% |

<!-- ![Human validation results](docs/task14d/figures/14_human_validation.png)

![Main research result](docs/task14d/figures/MAIN_RESULT.png) -->

Two independent, owner-attested reviewers provided 96 assessments across 48 distinct examples. Quadratic weighted kappa was 0.88, while exact holistic agreement was 56.25%.

Of the 48 reviewed examples, 42 achieved rule-based consensus, including 35 representative and seven diagnostic examples. Six disputed examples remain excluded pending genuine adjudication.

**Interpretation:** Rubric-based LLM judges can account for contextual correctness, relevance, completeness, and grounding, whereas semantic similarity measures proximity between text embeddings.

These comparisons support the usefulness of rubric-based evaluation on the reviewed subsets. They do not establish universal judge superiority, population-level accuracy, or a scientifically validated breakpoint.

The Llama evaluation uses a different, smaller subset; consequently, the table should not be interpreted as a direct ranking of all three judges.

### 4.2 Semantic Similarity Limitations and Judge Behaviour

Semantic similarity does not guarantee factual correctness.

One controlled example incorrectly claims that a pricing plan is cheaper under both usage scenarios, despite the narrative establishing otherwise.

| Metric | Observed value |
|---|---:|
| Raw cosine similarity | 0.7984 |
| Normalized semantic similarity | 0.8992 |
| Qwen judge score | 0.0000 |
| Human consensus score | 0.3125 |
| Absolute judge-semantic disagreement | 0.8992 |

The candidate answer shares relevant terminology with the reference but reverses an important factual relationship. The judge identifies the factual error, although its score also differs from the human assessment.

The original Groq experiment exhibits substantial judge-score saturation:

| Judge | Perfect scores | Percentage |
|---|---:|---:|
| GPT-OSS 120B | 73/100 | 73% |
| Qwen 27B | 87/100 | 87% |
| Combined | 160/200 | 80% |

The Sheshnag Llama cohort contains 29 perfect scores among 50 evaluations.

High perfect-score frequency may reflect genuinely strong answers, easy cases, rubric calibration, or other model-specific behaviour. Saturation alone does not establish judge failure.

<!-- Actual diagnostic cases: [Representative Case Studies](docs/task14d/REPRESENTATIVE_CASE_STUDIES.md) -->

### 4.3 Controlled Answer Variations and Cross-Judge Agreement

The controlled experiment evaluates intended answer transformations while keeping the narrative, question, reference, and judge configuration fixed.

<!-- ![Controlled answer category comparison](docs/task14d/figures/12_controlled_categories.png) -->

Selected mean judge scores:

| Intended answer category | GPT-OSS 120B | Qwen 27B |
|---|---:|---:|
| Reference equivalent | 0.995 | 1.000 |
| Correct verbose | 0.993 | 1.000 |
| Correct concise | 0.938 | 0.821 |
| Unsupported addition | 0.695 | 0.333 |
| Partially correct | 0.335 | 0.346 |
| Contradictory | 0.100 | 0.000 |

The two judge configurations apply different penalties to unsupported additions, concise answers, and other controlled transformations.

These observed differences suggest sensitivity to answer characteristics. They do not establish a causal verbosity bias because equivalence in underlying answer quality has not been established across all variants.

#### Cross-Judge Agreement

| Experimental cohort | Matched answers | Pearson correlation | Spearman correlation | Cross-judge MAE |
|---|---:|---:|---:|---:|
| Original answers | 100 | 0.738 | 0.377 | 0.0237 |
| Controlled answers | 107 | 0.923 | 0.912 | 0.1116 |

<!-- ![Original cross-judge agreement](docs/task14d/figures/13_agreement_original.png)

![Controlled cross-judge agreement](docs/task14d/figures/13_agreement_controlled.png) -->

The controlled cohort exhibits stronger correlation but larger absolute score differences. This demonstrates that correlation measures association rather than equality or correctness.

#### Disagreement Threshold Sensitivity

Evaluations are flagged for investigation when:

$$
D=|J-S|>\delta
$$

<!-- ![Disagreement threshold sensitivity](docs/task14d/figures/11_disagreement_flags.png) -->

| Threshold | Original GPT | Original Qwen | Controlled GPT | Controlled Qwen |
|---|---:|---:|---:|---:|
| 0.10 | 89% | 87% | 73.15% | 70.09% |
| 0.20 | 48% | 41% | 59.26% | 58.88% |
| 0.30 | 8% | 4% | 47.22% | 56.07% |
| 0.50 | 1% | 0% | 37.96% | 40.19% |

A lower threshold produces a larger review workload, whereas a higher threshold flags fewer evaluations.

Disagreement is a signal for further investigation, not a validated measure of judge error.

### 4.4 CPU/GPU Acceleration and GPU Batching

The matched CPU/GPU experiment uses the same 20 answer-reference pairs, FP32 precision, batch size 16, pinned MPNet model, and five measured repetitions per device.

| Device | Mean runtime | Mean throughput |
|---|---:|---:|
| CPU: Intel Core i7-13620H | 17.060 s | 1.174 pairs/s |
| GPU: NVIDIA RTX 4050 Laptop | 0.407 s | 49.189 pairs/s |

The mean paired CPU/GPU speedup is **41.94×**, with a sample standard deviation of 1.59 and a Student-t 95% confidence interval of **[39.97, 43.92]**.

This speedup applies to the measured local embedding workload, not the complete hosted inference pipeline.

#### Batch-Size Trade-off

<!-- ![GPU batch throughput](docs/task14d/figures/01_gpu_batch_throughput.png)

![GPU batch memory](docs/task14d/figures/02_gpu_batch_memory.png) -->

| Batch size | Mean throughput (pairs/s) | Throughput SD | Peak allocated memory (MiB) |
|---:|---:|---:|---:|
| 1 | 24.75 | 13.51 | 450.6 |
| 4 | 34.66 | 0.87 | 520.9 |
| 8 | 48.11 | 6.62 | 613.9 |
| 16 | 47.40 | 2.45 | 798.8 |
| 32 | 46.50 | 2.00 | 1,170.0 |
| 64 | 48.45 | 0.24 | 1,422.7 |

Increasing batch size initially improves throughput, but larger batches do not provide a universal monotonic improvement.

Batch size 8 achieves nearly the same mean throughput as batch size 64 while using substantially less allocated memory. Batch size 64 provides the highest observed mean throughput and lower measured variability.

<!-- ![Throughput and latency trade-off](docs/task14d/figures/03_throughput_latency.png) -->

A separate encode-only probe demonstrates that encode-call latency increases with larger batches, while throughput depends on configuration.

**Recommendation:** Select batch size according to throughput, latency, memory availability, and measured variability. Batch size 64 is the maximum tested configuration, not an established hardware capacity limit.

### 4.5 Numerical Precision and Similarity Computation

#### FP32 versus FP16

<!-- ![Numerical precision trade-off](docs/task14d/figures/04_precision.png) -->

| Batch size | Mean paired FP16 speedup | FP32 allocated memory | FP16 allocated memory |
|---:|---:|---:|---:|
| 32 | 2.32× | 1,175.2 MiB | 604.2 MiB |
| 64 | 2.47× | 1,429.3 MiB | 729.0 MiB |

The maximum observed raw cosine deviation between FP32 and FP16 is approximately 0.00044131.

No disagreement-threshold decisions changed at the tested threshold of 0.20 across the same 200 fixed judge decisions in each repetition.

These observations demonstrate a computational efficiency versus numerical fidelity trade-off. They do not guarantee stability for other inputs or thresholds.

FP32 remains the accepted scientific configuration. FP16 is treated as an optional performance optimization requiring numerical validation.

#### Paired Cosine versus Full Similarity Matrix

<!-- ![Similarity computation complexity](docs/task14d/figures/05_similarity_complexity.png) -->

For n matched answer-reference pairs with embedding dimension d:

| Method | Computational complexity | Output storage |
|---|---|---|
| Full similarity matrix | O(n²d) | O(n²) |
| Paired cosine similarity | O(nd) | O(n) |

At 1,024 pairs, the measured mean CPU tensor-kernel runtime decreases from 31.991 ms for the full matrix to 1.336 ms for paired computation.

Paired computation avoids generating unnecessary cross-pair similarities.

The tensor-kernel experiments use synthetic normalized embeddings and exclude transformer encoding. Theoretical output-memory estimates are distinguished from measured memory consumption.

### 4.6 Durable Execution and Pipeline Scalability

<!-- ![Checkpoint optimization](docs/task14d/figures/08_checkpoint.png) -->

Five paired measurements compare the original and optimized scheduling/persistence implementations using the same 99 simulated completions and 132 jobs.

| Metric | Original | Optimized |
|---|---:|---:|
| Mean measured runtime | 2.344 s | 1.195 s |
| Mean checkpoint publication time | 1.018 s | 0.435 s |

The combined optimization achieves:

- Mean paired speedup: **1.991×**.
- Student-t 95% confidence interval: **[1.571, 2.411]**.
- Mean paired checkpoint publication-time reduction: **57.17%**.

Durability requirements are preserved. The improvement reflects combined scheduler and persistence changes rather than an isolated checkpoint-only effect.

#### Pipeline Scalability

<!-- ![Simulated pipeline runtime](docs/task14d/figures/06_pipeline_runtime.png)

![Simulated pipeline throughput](docs/task14d/figures/07_pipeline_throughput.png) -->

| Simulated workload | Status |
|---:|---|
| 99 completions | Completed |
| 999 completions | Completed |
| 9,999 completions | Completed |
| 49,998 planned completions | Partial |

The simulations demonstrate software scheduling, checkpointing, persistence, and recovery behaviour. They do not represent actual hosted LLM inference.

The largest planned workload remained incomplete within its bounded execution conditions. Historical large-workload measurements with a single run are not assigned fabricated error bars.

### 4.7 Database Retrieval Performance

The isolated warm-cache database experiment compares indexed and unindexed queries using fixed synthetic payloads and 50-row result pages.

<!-- ![Database size trade-off](docs/task14d/figures/09_database_size.png)

![Pagination depth trade-off](docs/task14d/figures/10_pagination_depth.png) -->

Results for 50,000 synthetic records:

| Pagination offset | Unindexed mean latency | Indexed mean latency |
|---:|---:|---:|
| 0 | 24.322 ms | 0.069 ms |
| 25,000 | 274.834 ms | 1.301 ms |
| 49,950 | 478.276 ms | 2.128 ms |

Each condition contains 15 measured warm-cache observations.

Indexing substantially reduces retrieval overhead, although deeper offset-based pagination remains more expensive.

A separate historical application benchmark combining a covering index and rowid-first payload retrieval reduced median deep-page latency from 206.44 ms to 71.99 ms, corresponding to a 2.87× improvement.

The isolated database benchmark and historical application benchmark use different schemas and retrieval configurations and are not pooled.

### 4.8 Actual Distributed Inference and Whole-System Bottlenecks

The Sheshnag experiment completed actual hosted inference across all 50 narrative cases.

| Execution stage | New successful hosted completions |
|---|---:|
| Initial smoke experiment | 6 |
| Stage A | 30 |
| Stage B | 64 |
| **Total** | **100** |

The completed workload contains 50 candidate generations, 50 judge evaluations, 50 local semantic comparisons, and 50 merged evaluation records.

<!-- ![Actual Sheshnag stages](docs/task14d/figures/15_sheshnag_stages.png) -->

These stages provide descriptive distributed-inference measurements rather than a controlled causal batch-size comparison.

#### Amdahl's Law and System Bottlenecks

<!-- ![Whole-system bottleneck analysis](docs/task14d/figures/16_bottlenecks.png) -->

In Stage B:

- End-to-end execution time: 1,408.297 seconds.
- Local semantic processing time: 25.250 seconds.
- Local semantic fraction: approximately 1.79%.

Using Amdahl's law:

$$
Speedup=\frac{1}{(1-p)+p/s}
$$

Even eliminating the complete local semantic phase yields an optimistic sequential speedup of approximately **1.0183×**, assuming the remaining execution schedule is unchanged.

Therefore, the measured 41.94× local CPU/GPU speedup cannot be interpreted as a 41.94× improvement in end-to-end hosted inference.

Further whole-system acceleration requires attention to remote execution and scheduling bottlenecks. Uninstrumented timing components are not assigned invented quota, polling, or checkpoint durations.

## 5. Where the System Breaks and Why

| Observed limitation | Evidence and interpretation |
|---|---|
| Semantic similarity versus correctness | High semantic similarity can accompany factual errors and unsupported additions. |
| Judge-score saturation | A large proportion of original answers receives maximum judge scores, limiting score discrimination. |
| Judge disagreement | Different judge configurations apply different penalties to answer transformations. |
| Human disagreement | Six reviewed examples remain disputed and require genuine adjudication. |
| GPU batch scaling | Throughput plateaus while allocated memory increases; the exact maximum feasible batch size is unestablished. |
| Reduced numerical precision | FP16 introduces small numerical deviations that may affect near-threshold decisions. |
| Full similarity matrix | Unnecessary cross-pair comparisons introduce quadratic computational and storage requirements. |
| Durable execution overhead | Repeated full-state publication and scheduling introduce additional processing costs. |
| Database retrieval | Deep offset-based pagination remains costly even with indexing. |
| Remote execution | Model availability, loading failures, and remote execution dominate important operational limitations. |
| Large workloads | The 49,998-completion simulation remained partial, and the original 50,000 actual-inference target was not achieved. |

Observed failures are distinguished from possible explanations. Unverified worker-side causes, model biases, and hardware behaviour are not presented as established causal findings.

### Breakpoint Status

**NOT_ESTABLISHED**

Although the experiments identify automatic-evaluator disagreements, score saturation, answer-transformation sensitivity, and systems limitations, they do not establish a scientifically validated judge-reliability breakpoint.

A validated breakpoint would require sufficient independently reviewed examples, an established ordered challenge variable, and independent validation of the proposed threshold or change point.

## 6. Evidence-Based Recommendations

1. Use rubric-based LLM evaluation as the primary automatic quality assessment method for the reviewed task, supported by human evaluation and semantic similarity.
2. Treat judge-semantic disagreement as a review signal rather than a confirmed judge failure.
3. Retain FP32 for accepted scientific evaluation and validate numerical tolerances before adopting FP16.
4. Select GPU batch sizes according to measured throughput, latency, memory usage, and variability.
5. Use paired cosine computation instead of full similarity matrices when only matched comparisons are required.
6. Preserve incremental durable execution, checkpointing, and duplicate-prevention mechanisms.
7. Optimize database retrieval using appropriate indexing and efficient pagination strategies.
8. Prioritize remote execution and scheduling bottlenecks when improving end-to-end hosted inference performance.

## 7. Limitations

- The dataset is an AI-assisted authored convenience sample rather than a representative real-world narrative corpus.
- Human validation covers a selected subset; six disputes remain unresolved.
- The Sheshnag experiment uses the same model for candidate generation and judging, introducing potential self-preference.
- Hosted model artifact revisions and remote serving hardware are not fully verified.
- Most hosted logical requests have one realized response rather than repeated independent inference.
- Local performance measurements are limited to the tested hardware and within-session repetitions.
- Some historical large-workload measurements contain only one observation.
- The 50,000 actual hosted completion objective remains unmet.
- A scientifically validated judge-reliability breakpoint has not been established.

## 8. Experiment Execution and Reproducibility

JudgeBreakPoint supports reproducible downstream analysis using preserved actual inference outputs, semantic similarity measurements, human assessments, and systems benchmark observations.

The reproduction workflow regenerates the main experimental findings without requiring new hosted inference or transformer embedding computation.

### 8.1 Repository Setup

Clone the repository:

```bash
git clone https://github.com/meet272002/JudgeBreakPoint.git
cd JudgeBreakPoint
```

Use an existing compatible Python environment or prepare an environment using the repository's dependency lockfiles and documented deployment profiles.

The documented deployment environment targets CPython 3.12.

Environment verification:

```bash
python -m deployment.preflight
```

Detailed instructions: [Deployment Guide](docs/task10/DEPLOYMENT_GUIDE.md)

The reproduction workflow does not require Groq credentials, Sheshnag credentials, GPU access, or downloaded embedding model weights once the required software dependencies and preserved artifacts are available.

### 8.2 One-Command Reproduction

From the repository root in Windows CMD:

```cmd
Reproduce-Main-Results.cmd
```

To generate results in a separate output directory:

```cmd
Reproduce-Main-Results.cmd --output .local-tmp\faculty-demo-quick
```

For complete research figure regeneration:

```cmd
Reproduce-Main-Results.cmd --mode full --output .local-tmp\faculty-demo-full
```

The underlying Python module can also be executed directly using the prepared environment:

```bash
python -B -m Scripts.reproduce_main_results --mode full --output .local-tmp/faculty-demo-full
```

Implementation:

- [Windows Reproduction Launcher](Reproduce-Main-Results.cmd)
- [Python Reproduction Module](Scripts/reproduce_main_results.py)

### 8.3 Reproduction Workflow

```mermaid
flowchart TD
    A[Frozen Experimental Artifacts] --> B[SHA-256 Integrity Verification]
    B --> C[Candidate, Judge and Similarity Reconciliation]
    C --> D[Scientific Metric Reconstruction]
    E[Preserved Human Assessments] --> F[Human Validation Analysis]
    G[Raw Benchmark Measurements] --> H[Performance Statistics]
    D --> I[Statistical Analysis]
    F --> I
    H --> I
    I --> J[Research Tables and Figures]
    J --> K[Main Result and Output Manifest]
```

The reproduction workflow:

1. Validates 31 frozen input artifacts against their expected SHA-256 hashes.
2. Loads and verifies the original, controlled, and Sheshnag experimental cohorts.
3. Validates candidate answer identities, judge responses, semantic measurements, and experimental provenance.
4. Reconstructs scientific evaluation metrics and canonical observation counts.
5. Verifies preserved human reviewer submissions and calculates human-relative evaluation metrics.
6. Recalculates benchmark statistics, paired speedups, and uncertainty estimates.
7. Regenerates research tables and figures.
8. Exports the primary findings, output manifest, and execution verification report.

Frozen research artifacts remain separate from generated reproduction outputs.

### 8.4 Generated Outputs

The default reproduction output directory is:

```text
docs/task14d/reproduction_outputs/
```

A separate output directory can be selected using the `--output` argument.

| Output | Description |
|---|---|
| `MAIN_RESULT.md` | Human-readable primary research finding |
| `MAIN_RESULT.json` | Structured primary research results |
| `MAIN_RESULT.png` | Main human-validation figure |
| `MAIN_RESULT.svg` | Vector version of the main figure |
| `scientific_statistics.json` | Scientific evaluation statistics |
| `benchmark_statistics.json` | Systems performance statistics |
| `controlled_categories.csv` | Controlled answer category comparisons |
| `paired_judges.csv` | Cross-judge comparison results |
| `human_validation.json` | Imported human-validation results |
| `output_manifest.json` | Deterministic output hashes |
| `RUN_VERIFICATION.json` | Execution status and runtime |

Full reproduction mode generates 18 PNG/SVG figure pairs from the preserved experimental evidence.

Existing full outputs: [Reproduced Research Results](docs/task14d/reproduction_final)

### 8.5 Recorded Reproduction Verification

| Verification | Recorded result |
|---|---|
| Quick reproduction — Run 1 | 4.102 seconds |
| Quick reproduction — Run 2 | 4.032 seconds |
| Isolated release reproduction | 7.474 seconds |
| Full figure reproduction | 12.758 seconds |
| Deterministic output hashes | Matching |
| Frozen input hashes | Unchanged |
| New hosted inference calls | 0 |
| New transformer embedding computations | 0 |
| Human reviewer-item assessments included | 96 |

Runtime-dependent metadata is excluded from deterministic output hash comparisons.

The isolated release verification reused an existing dependency environment. It does not establish successful installation from scratch on every platform.

Verification evidence:

- [Reproducibility Report](docs/task14d/REPRODUCIBILITY_REPORT.md)
- [Reproduction Verification](docs/task14d/REPRODUCTION_VERIFICATION.json)
- [Isolated Release Verification](docs/task14d/CLEAN_CLONE_VERIFICATION.json)
- [Full Run Verification](docs/task14d/reproduction_final/RUN_VERIFICATION.json)

### 8.6 Original Experiment Execution versus Analysis Reproduction

| Aspect | Original experiment execution | Downstream reproduction |
|---|---|---|
| Hosted model inference | Generates new responses | Uses preserved responses |
| Semantic embeddings | Computes new embeddings | Uses preserved similarity measurements |
| Hardware benchmarking | Measures actual hardware performance | Recalculates saved measurements |
| Human evaluation | Collects genuine assessments | Uses preserved assessments |
| Provider credentials | Required for hosted execution | Not required |
| Statistical analysis | Yes | Yes |
| Research figure generation | Yes | Yes |

The one-command reproduction workflow regenerates analysis from actual experimental artifacts. It does not replay hosted inference, independently recompute MPNet embeddings, or repeat hardware benchmarks.

Fresh hosted execution requires appropriate credentials, available model infrastructure, matching experimental configurations, and separate authorization.

### 8.7 Interactive Research Dashboard

To start the read-only final research dashboard:

```cmd
Start-Final-Demo.cmd
```

Open:

```text
http://127.0.0.1:8784
```

The launcher disables live hosted execution and restores the saved research snapshots using the existing application environment and prebuilt frontend.

The dashboard supports:

- Experiment snapshot selection.
- Candidate and judge configuration comparisons.
- Exploratory disagreement-threshold adjustment.
- Individual response inspection.
- Historical benchmark exploration.
- Research result export.

Primary experimental snapshots:

| Snapshot | Evaluation records |
|---|---:|
| Original Groq — task05 | 200 |
| Controlled Groq — task13 | 217 |
| Final Sheshnag — sheshnag_ca1240b4c660c109 | 50 |

Overlapping historical snapshots are not counted multiple times.

The dashboard retains historical whole-cohort scientific-status views. Latest scoped human-validation findings are available through TASK14D reports and regenerated main results.

Demonstration instructions: [Faculty Demo Guide](docs/task14d/FACULTY_DEMO_GUIDE.md)

### 8.8 Research Artifact Organization

| Repository directory | Purpose |
|---|---|
| `benchmarks/` | Frozen benchmark datasets |
| `experiment_runs/` | Preserved experimental outputs |
| `Scripts/` | Inference, evaluation, benchmarking and analysis code |
| `backend/` | API, database and execution management |
| `frontend/` | Interactive research dashboard |
| `deployment/` | Environment and deployment configuration |
| `tests/` | Automated verification tests |
| `docs/task14d/` | Final experimental methodology, statistics, figures and reproducibility evidence |

The master evidence index connects the experimental claims to their supporting artifacts.

[Master Evidence Index](docs/task14d/MASTER_EVIDENCE_INDEX.md)

### 8.9 Final Experimental Summary

| Research evidence | Count or status |
|---|---|
| Actual hosted completions | 617 |
| Actual judge evaluations | 467 |
| Actual Sheshnag completions | 100 |
| Frozen narrative cases | 50 |
| Controlled answer drafts | 109 |
| Human-reviewed examples | 48 |
| Human reviewer-item assessments | 96 |
| Consensus-resolved examples | 42 |
| Human disputes pending | 6 |
| Largest fully completed simulation | 9,999 completions |
| Synthetic database workload | 50,000 records |
| Documented experiments | 12 |
| Generated research figure pairs | 18 |
| Reported final backend regression | 513 passed, 1 CUDA skip |
| Scientifically validated breakpoint | NOT_ESTABLISHED |

The project demonstrates the importance of independently validating automatic evaluation scores, measuring computational trade-offs under controlled conditions, preserving durable experiment state, and distinguishing local component acceleration from whole-system performance.

The original 50,000 actual hosted-inference objective remains unmet. Actual inference, simulated execution, and synthetic database evidence are reported separately.

## 9. Conclusion

JudgeBreakPoint investigates the reliability of LLM-based answer evaluation alongside the computational challenges of executing evaluation pipelines at scale.

On the reviewed representative subsets, all three evaluated judge configurations exhibit lower observed human-relative mean absolute error than normalized semantic similarity.

However, judge-score saturation, differing responses to controlled answer variations, human disagreement, and semantic limitations demonstrate why automatic evaluation should not be treated as an unquestionable measure of correctness.

The systems experiments demonstrate measurable benefits from GPU acceleration, appropriate batching, numerical precision optimization, paired cosine computation, durable execution, and indexed database retrieval. They also show that accelerating a local component does not necessarily produce substantial end-to-end speedup when remote execution dominates.

The project provides preserved experimental evidence, documented measurement procedures, statistical uncertainty, an interactive research dashboard, and a credential-free one-command workflow for regenerating the main research results.

A scientifically validated judge-reliability breakpoint remains unestablished and is retained as an explicit research limitation.
