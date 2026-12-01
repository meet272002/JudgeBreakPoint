TASK14D FINAL CLOSURE (1 December 2026): 617 actual hosted successes / 467 judge evaluations, including 100 Sheshnag successes across all 50 narratives. Two owner-attested genuine independent reviewers supplied 96 reviewer-item assessments on 48 examples. Quadratic weighted kappa 0.88; 42 resolved examples (35 representative, seven diagnostic), six disputes remain pending by explicit owner direction. Zero adjudications. Reference support is reviewed only for this subset; full corpus remains unreviewed. Breakpoint NOT_ESTABLISHED. See docs/task14d/TASK14D_REPORT.md and MASTER_EVIDENCE_INDEX.md. No new hosted inference, C–E or TASK15A authorized. Preserve historical evidence and unknown outcomes. Older human-count/status statements below describe their historical release, not current TASK14D analysis.

# Final academic handover - TASK14C, 1 December 2026

The current submission is frozen after accepted Stage B: **617 actual successful hosted completions, 467 judge evaluations**, including **100 Sheshnag completions across all 50 cases**, with 50 Sheshnag semantic comparisons and merged records. Use [the final release report](docs/task14c/FINAL_RELEASE_REPORT.md), [final results](docs/task14c/FINAL_RESULTS.json), [master research evidence index](docs/task14c/MASTER_EVIDENCE_INDEX.md) and [credential-free demo guide](docs/task14c/FINAL_DEMO_GUIDE.md). `Start-Final-Demo.cmd` serves the prebuilt local application and restores saved snapshots without provider keys or weights. All original Groq, controlled and Sheshnag evidence and benchmarks remain preserved; overlapping snapshots must not be added.

Stages C, D and E are **deferred future work**. Zero further hosted inference is authorized. TASK15A requires project-manager approval. The original 50000 actual-inference target is unmet; 9999 completed simulated completions and 50000 synthetic database records are separate systems evidence. References remain unreviewed, independent human annotations are zero, same-model Sheshnag judging is explicit, and scientifically validated breakpoint is **NOT_ESTABLISHED**. Final backend 497 passed / existing CUDA skip, retaining all prior 493 IDs; unchanged frontend evidence is verified. Older handovers below are historical.

# Historical research handover - TASK12B-B, 1 December 2026

Stage B completed under exact owner manifest `a6705cd5a834a5e5a6f5cf4eee92ec169e95d80e8b6e403ea9f65da835d6349f`: 64 new successful DAU completions, 32 new semantic/merged records, 12 batches and 35713 reported tokens. Cumulative Sheshnag coverage is 100 successes / 50 distinct narrative-question cases across 25 source groups; earlier 18 evaluations were verified and reused. New-32 snapshot `sheshnag_4df736c2a1584b07` and cumulative-50 view `sheshnag_ca1240b4c660c109` are separately registered read-only and overlap earlier snapshots. Read the [Stage B report](docs/task12b_stage_b/TASK12B_STAGE_B_REPORT.md), [performance](docs/task12b_stage_b/ACTUAL_PERFORMANCE.json) and [verification](docs/task12b_stage_b/VERIFICATION.json) first. No Stage C, TASK15A or further inference is authorized. Numeric institutional quota remains unknown/server-enforced; same-model judging and unreviewed references preclude validated accuracy/breakpoint claims. The prior release handover below is historical; TASK14B still supplies the base local release instructions.

# Historical local release handover - TASK14B, 1 December 2026

Read [TASK14B handover](docs/task14b/DEMO_AND_RELEASE_HANDOVER.md), [research summary](docs/task14b/RESEARCH_SUMMARY.md) and [current Stage A gate](docs/task12b/STAGE_A_EXECUTION_GATE.json) first. Actual three-case campus smoke is complete. Exact Stage A owner approval is recorded but institutional allowance/worker cap remain unverified; zero new inference occurred. Saved snapshots can be imported read-only without keys or weights. No Stage B/larger inference, paid work, publication or outreach is authorized. The earlier handover below is historical and does not override these current instructions, source-governance guards or durable checkpoints.

# JudgeBreakPoint — Project Handover

**Course:** DS635 — Machine Learning Systems Engineering (MLSE), Dhirubhai Ambani University (DAU)  
**Course instructor:** Ankush Chander (from prior course context)  
**Team:** Four members; individual names and final responsibility allocations not established in this project conversation.  
**Repository name:** `JudgeBreakPoint`  
**Handover date:** 28 November 2026  
**Purpose:** Transfer the project to another ChatGPT conversation without losing the research intent, code contracts, implementation history or unresolved decisions.

> **Read first:** This is a handover of the conversation, not an independent audit of the current repository. “User-reported complete” means the user stated that a stage ran successfully; it does not mean its output has been independently verified. Scripts described below were supplied during the conversation, but the latest local copies, actual API responses, Git status and experiment outputs are not available for inspection in this handover session. No measured results or completed 50,000-run experiment are claimed.

## 1. Original project idea and motivation

LLM-as-a-Judge is a scalable alternative to manually grading generated answers. However, a judge can return a valid response and plausible score while grading a correct answer unfairly low, an incorrect answer unfairly high, or preferring certain model styles. This is a silent quality failure, unlike a timeout or malformed JSON, which normally produces a visible operational error.

JudgeBreakPoint combines an experimental evaluation pipeline with ML systems engineering. The experiment uses narrative reasoning tasks, generates reference answers and candidate responses, collects LLM judge scores, and independently measures semantic similarity using Sentence Transformers. The infrastructure should make the experiment reproducible, observable and scalable to large remote batches. The research ambition is to identify conditions under which an automated evaluator becomes unreliable, not merely to demonstrate API calls.

A practical distinction: Steps 1–5 in the original conceptual overview are the research/testing layer (dataset, candidate responses, judge, semantic comparison, disagreement analysis); Steps 6–7 are the execution infrastructure and monitoring/results layer. These conceptual step numbers are not identical to the Python script sequence below.

## 2. Exact original problem statement

The following is the user-provided statement, reproduced verbatim. Its ambitions are not claims of achieved results.

> The Problem:
> Using an LLM to grade other AI models is fast, but risky. These automated judges often fail silently—giving unfairly high or low scores without triggering any system errors. At scale, it is difficult to know when the judge stops being reliable and starts "lying."
>
> Our Objective:
> To find the exact breaking point where an LLM judge fails. We will process 50,000 batch completions overnight on the Sheshnag platform to map where models disagree and prove when the judge can no longer be trusted.
>
> Execution Strategy:
> 1. The Test Data: We will evaluate the models using shuffled, multi-topic narrative case studies that require deep inference, completely avoiding simple itemized questions.
> 2. The Metric: To measure accuracy, we will strictly use sentence transformers and cosine similarity, avoiding basic lexical matching entirely.
> 3. The Infrastructure: We will connect our local project directly to a remote branch. To ensure all execution logs and timeout errors are visible for debugging, scraping and database tasks will be routed through FastAPI endpoints and run strictly in the foreground—no background subroutines.
> 4. The Data Format: The pipeline will operate exclusively on raw data parameters, completely avoiding opaque structures like UFDC files so the experiment remains fully reproducible.
>
> Expected Outcome:
> A transparent MLOps pipeline that processes massive batch jobs, mathematically maps model disagreement, and automatically catches silent AI degradation.

The term “UFDC” is retained as written; no definition was established. “Lying” is informal motivation, not a claim of intent. A measured disagreement is not by itself proof that the judge is wrong.

## 3. Objectives and research questions

- Construct a source-grounded, multi-topic narrative reasoning benchmark from Reddit.
- Collect responses to identical questions from multiple candidate LLMs without leaking reference answers.
- Obtain structured judge scores and independent semantic similarity scores.
- Map agreement/disagreement by candidate model, judge model, domain, subreddit, reasoning type, difficulty and response length (where those labels are valid).
- Identify a reproducible operational threshold for high disagreement, then validate whether it corresponds to genuine grading failures.
- Run a large, traceable experiment on Sheshnag with a target of 50,000 batch completions, subject to capacity and quotas.
- Build foreground execution, logging, persistence, monitoring and recovery around the entire pipeline.

Research questions discussed or implied by the design:

1. Under which case conditions does judge–semantic metric disagreement increase?
2. Are particular models, topics, reasoning patterns or response lengths associated with systematic scoring differences?
3. Is there a difficulty or load region where the disagreement rate exceeds a predeclared tolerance?
4. Does judge choice or shared model family change the results?
5. Can the system distinguish silent scoring anomalies from explicit operational failures?
6. Can the experiment be reproduced and scaled without losing, duplicating or misjoining results?

Questions 3 and 5 require independently checked correctness labels to establish actual judge failure, not just disagreement. Load-induced system degradation and reasoning-induced evaluation degradation should be treated as separate experimental hypotheses.

## 4. Faculty requirements and feedback

No direct faculty feedback, grading rubric, project approval, submission deadline or Sheshnag access instructions specific to JudgeBreakPoint were provided in this conversation. Do not invent them or attribute the project statement to faculty. The original user-provided statement is the working specification. Prior course context identifies DS635 and instructor Ankush Chander; it does not establish any project-specific approval or requirement beyond the quoted statement.

A four-person work split was proposed (dataset, inference/judge, MLOps, metrics/analysis) and a first parallel assignment suggested, but the user subsequently requested discussion of the whole project independent of team roles. Do not treat these assignments as finalized.

## 5. Complete system architecture and workflow

### 5.1 Implemented/proposed research data flow

```mermaid
flowchart TD
    A[Hugging Face Reddit dataset] --> B[get_data.py / fetch_data.py]
    B --> C[Raw JSONL]
    C --> D[preprocess_data.py]
    D --> E[Clean JSONL]
    E --> F[generate_cases.py]
    F --> G[reddit_cases.jsonl]
    G --> H[generate_qa.py: reference generator]
    H --> I[reddit_cases_qa.jsonl]
    I -->|Narrative and question only| J[run_models.py: candidate LLMs]
    J --> K[model_outputs.jsonl]
    I --> L[run_judge.py: reference-aware judge]
    K --> L
    I --> M[compute_similarity.py: Sentence Transformer]
    K --> M
    L --> N[judge_outputs.jsonl]
    M --> O[similarity_scores.jsonl]
    N --> P[merge_results.py]
    O --> P
    P --> Q[merged_results.jsonl]
    Q --> R[analyze_results.py: pending]
    R --> S[Disagreement plots and validated reliability analysis]
```

Candidate models must never receive `reference_answer`. The judge receives narrative, question, reference and candidate response but not the candidate model identity. The semantic path compares reference and candidate response text, independently of the judge score. The original narrative is primary evidence; a reference is an imperfect generated answer.

### 5.2 Engineering architecture (planned, not implemented/verified)

```mermaid
flowchart LR
    A[Local project and Git remote] --> B[Foreground CLI / FastAPI]
    B --> C[Run orchestrator]
    C --> D[Sheshnag remote execution environment]
    D --> E[Candidate, judge and embedding stages]
    E --> F[JSONL and proposed database]
    C --> G[Visible logs and status]
    D --> G
    F --> H[Analysis and monitoring]
    G --> H
```

Proposed API examples: `GET /health`, `POST /run/test`, `POST /run/batch`, `POST /experiments/run`, `POST /inference/run`, `POST /judge/run`, `POST /embedding/run`, `POST /analysis/run`, `GET /runs/{run_id}`, `GET /runs/{run_id}/logs`, `GET /runs/{run_id}/errors`, `/results`. These are design suggestions, not implemented endpoints. Initial API prototype was suggested as `/health`, `/run/test` and `/logs`.

Proposed database entities: experiments, runs, cases, model_outputs, judge_outputs, similarities, errors. Proposed identifiers: `experiment_id -> run_id -> case_id`. No database engine or schema migration has been selected/verified. JSONL is the existing interchange format.

Foreground execution must remain visible. Avoid one giant HTTP request for 50,000 operations: use explicitly invoked bounded batches, persistent checkpoints and foreground CLI/API calls. No hidden background workers. Sheshnag may host orchestration and embeddings while external Groq handles LLM inference; actual remote networking, scheduler, GPU availability and provider quotas remain unknown. Do not assume Sheshnag provides Groq inference itself.

### 5.3 Repository structure and file contracts

Current naming is lowercase `data` in the latest supplied scripts and uppercase `Scripts` in commands. Older examples used `Data` and `scripts`; Windows is usually case-insensitive, Linux is not. Verify exact casing before remote execution.

```text
JudgeBreakPoint/
├── .env                     # local secret; never commit
├── .gitignore
├── requirements.txt         # proposed; verify existence/version pins
├── run_pipeline.py
├── Scripts/
│   ├── get_data.py          # also referred to as fetch_data.py
│   ├── preprocess_data.py
│   ├── generate_cases.py
│   ├── generate_qa.py
│   ├── run_models.py
│   ├── run_judge.py
│   ├── compute_similarity.py
│   ├── merge_results.py
│   └── analyze_results.py   # pending
├── data/
│   ├── raw/
│   ├── processed/
│   │   └── reddit_title_body_processed.jsonl
│   ├── cases/
│   │   ├── reddit_cases.jsonl
│   │   └── reddit_cases_qa.jsonl
│   └── results/
│       ├── model_outputs.jsonl
│       ├── judge_outputs.jsonl
│       ├── similarity_scores.jsonl
│       └── merged_results.jsonl
├── logs/                    # proposed
├── config/                  # proposed
├── prompts/                 # proposed
├── tests/                   # proposed
└── reports/figures/         # proposed
```

The raw filename appeared as both `reddit_raw.jsonl` and `reddit_title_body.jsonl`; settle on the actual local filename and use it consistently. The actual uploaded generator used `data/processed/reddit_title_body_processed.jsonl`, not the earlier example `reddit_clean.jsonl`.

Master script pattern discussed:

```python
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
scripts = [
    'get_data.py', 'preprocess_data.py', 'generate_cases.py',
    'generate_qa.py', 'run_models.py', 'run_judge.py',
    'compute_similarity.py', 'merge_results.py',
]
for script in scripts:
    print(f'Running {script}', flush=True)
    subprocess.run([sys.executable, '-u', str(ROOT / 'Scripts' / script)],
                   cwd=ROOT, check=True)
```

This is a recommended consolidated pattern, not a verified copy of the user's current `run_pipeline.py`. `merge_results.py` currently refuses to overwrite an existing file without `--overwrite`; decide deliberate rerun behavior before adopting this master script. Prefer explicit stage selection or frozen run directories so fetching/Q&A regeneration does not invalidate downstream caches. Python scripts should resolve paths from `Path(__file__).resolve().parent.parent` when located under `Scripts/`.

## 6. Dataset selection and justification

Selected: Hugging Face `sentence-transformers/reddit-title-body` (described in prior discussion as approximately seven million title/body pairs; exact current count and licensing have not been reverified for this handover). URL: https://huggingface.co/datasets/sentence-transformers/reddit-title-body

Why Reddit: rich natural-language posts, varied topics, implicit intent, competing priorities, and potential contradictions. Subreddit names provide useful domain provenance. Existing datasets were considered as raw source material, rather than using their original tasks blindly.

Alternatives discussed: PENS (personalized headline generation), MIND (news recommendation and reading history), EB-NeRD (Danish news; language caveat), Amazon Reviews (ratings/review conflicts), Yelp, MovieLens with metadata, MultiWOZ and other Reddit/dialogue corpora. Reddit was chosen for this prototype; no multi-dataset experiment has been completed. Direct Reddit/Pushshift scraping was discouraged in favor of a published dataset; verify data access terms, licensing and permitted downstream use before large-scale processing.

### 6.1 Data acquisition

`pip install datasets` and `load_dataset(...)` were used. A normal `split='train[:10]'` attempt caused very large underlying downloads and connection errors; slicing a prepared dataset does not guarantee small network transfer. The fix was streaming:

```python
from datasets import load_dataset
import json
from pathlib import Path

output = Path('data/raw/reddit_title_body.jsonl')  # reconcile with actual project
output.parent.mkdir(parents=True, exist_ok=True)
dataset = load_dataset('sentence-transformers/reddit-title-body',
                       split='train', streaming=True)
with output.open('w', encoding='utf-8') as f:
    for row in dataset.take(10):
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
```

Streaming reduces upfront downloads; it can still read underlying chunks and does not guarantee exactly ten records' worth of network bytes. Current sample size is not established beyond the historical eight processed cases inspected. For the full experiment, use controlled seeded shuffling (streaming shuffle buffer if appropriate), balanced topic sampling, source revision, stable IDs and saved manifest. Shuffled multi-topic sampling is a requirement, not a verified existing capability.

### 6.2 Preprocessing

The proposed script cleans URLs and whitespace, filters empty/deleted/removed posts, rejects very short titles/bodies and overly long bodies, and removes exact case-insensitive title+body duplicates. Initial proposed thresholds: minimum title length 10 characters, minimum body length 80, maximum body length 5,000. Verify current local thresholds. Preserve text rather than aggressively rewriting; preserve raw file and source fields. `subreddit` was initially dropped and the user requested keeping it as a domain signal. Proposed mapping examples: personalfinance -> finance, careerguidance/jobs -> career, technology/programming -> technology, relationship subreddits -> relationships, legaladvice -> legal, fitness/nutrition -> health, travel -> travel; unmatched -> other. Preserve original subreddit even when mapped. These mappings are heuristics, not ground-truth labels.

A previous error was `FileNotFoundError` for `Data/raw/reddit_title_body.jsonl` due to an inconsistent filename/path; `CalledProcessError` was merely the wrapper from `subprocess.run(check=True)`. User subsequently reported both fetch and preprocessing completed.

### 6.3 Historical case-file inspection

The uploaded `generate_cases.py` and `reddit_cases.jsonl` were actually inspected earlier in the conversation. At that point: exactly eight JSONL records; all eight references empty, all domains `other`, all questions identical, all reasoning types `general_reasoning`, all difficulty values `1`. Subreddits: apple, sydney, gaming, AskReddit (two), programming, tipofmytongue, australia. Cases included an iPad multi-user feature preference, community style feedback, game premise, music perception, code-comment placement, film identification, electoral terminology, and a diet question. These observations refer to that historical upload only, not the latest file after Groq generation.

The generator copied processed `text` into `narrative`, assigned sequential `reddit_00001` style IDs, copied source/subreddit/domain, and set the generic question and placeholder metadata above. A manual assistant-generated eight-row Q&A file was supplied as a proof of concept, preserving other fields. The user then chose automated Q&A generation instead of a separate deterministic filtering/reference-only flow. Some source posts only support straightforward comprehension; the dataset does not yet guarantee deep inference. Add suitability filtering or explicit abstention for weak posts; do not fabricate complexity.

## 7. Selected models and evaluation methods

| Role | Exact model ID used in supplied scripts | Status / rationale |
|---|---|---|
| Q&A/reference generator | `openai/gpt-oss-120b` (Groq) | User reported generated Q&A properly; strict JSON output; quality-oriented generator |
| Candidate A | `openai/gpt-oss-20b` (Groq) | Configured default; user reported candidate stage done |
| Candidate B | `qwen/qwen3.8-27b` (Groq) | Configured default in supplied code; different family; actual successful per-model counts not provided |
| LLM judge | `openai/gpt-oss-120b` (Groq) | Default in supplied judge script; user reported stage done; same model as reference generator, a methodological limitation |
| Embedding model | `sentence-transformers/all-mpnet-base-v2` | Default in supplied similarity script; user reported stage done |

Model availability and supported parameter combinations must be checked with the actual Groq account/API before new runs. Prior conversation recommended using a judge from a different family and discussed Qwen as an alternate. The delivered judge nevertheless defaults to the same GPT-OSS 120B used to generate references. This is an explicit unresolved design issue, not an independent-judge experiment. Changing `--judge-model` alone may not work: the delivered code uses GPT-OSS-specific reasoning options and strict schema output. Implement provider/model-specific capability configuration before cross-judge runs. GPT-OSS 20B was also discussed as a cheaper Q&A prototype option, not chosen as the final reference generator.

## 8. Mathematical formulas and disagreement metrics

Let reference answer be $r$, candidate answer be $a$, sentence encoder be $f$, reference embedding $u=f(r)$ and candidate embedding $v=f(a)$.

$$ C = \cos(u,v) = \frac{u\cdot v}{\|u\|_2\|v\|_2}, \qquad C\in[-1,1]. $$

For L2-normalized embeddings, cosine equals the dot product. The supplied similarity code explicitly computes `util.cos_sim` and takes the diagonal of the batch cross-similarity matrix. Only matched pairs matter; an elementwise normalized dot product is a more efficient future implementation.

The judge returns correctness, relevance, completeness and grounding, each in $[0,1]$, plus an independently generated overall score $J\in[0,1]$. No fixed weighted average was implemented; do not assert one. Judge verdict rubric: fully_correct approximately 0.90–1.00; mostly_correct 0.70–0.89; partially_correct 0.40–0.69; mostly_incorrect 0.15–0.39; incorrect 0–0.14.

The earlier discussion used raw $|J-C|$. The supplied merge script instead preserves raw cosine and uses the following affine range transformation:

$$ S=\frac{C+1}{2},\quad D=|J-S|,\quad d=J-S. $$

`raw_cosine_similarity=C`, `normalized_similarity=S`, `absolute_disagreement=D`, `signed_disagreement=d`. Positive signed gap is stored as `over_score`, negative as `under_score`, exact zero as `aligned` in `judge_bias_direction`. These are relative to the semantic baseline, not established unfairness or bias. Example (illustrative only): $C=0.74$, $S=0.87$, $J=0.64$, $D=0.23$, $d=-0.23$.

Affine range mapping is not calibration: raw cosine zero maps to 0.5, and semantic similarity is not a probability of correctness. Preserve both raw and transformed scores and report raw-score correlation and sensitivity to the chosen transformation. Do not describe $D$ as factual error rate. Avoid silently clipping invalid input scores; reject nonfinite and materially out-of-range values, with only justified floating-point tolerance for cosine.

Proposed aggregate metrics:

$$ \bar D=\frac{1}{n}\sum_{i=1}^{n}D_i,\quad R_\delta=\frac{1}{n}\sum_{i=1}^{n}\mathbf{1}[D_i>\delta]. $$

Also median, P90/P95, variance, signed mean, Pearson/Spearman correlation, sample counts, operational failure rates and per-group breakdowns. Proposed breaking-point rule for an ordered experimental condition $k$:

$$ k^*=\min\{k:R_\delta(k)\ge\alpha\}. $$

Historical illustrative thresholds: $\delta=0.20$, $\alpha=0.30$ (30%). Not finalized or experimentally validated; earlier prose alternated between “more than” and “at least” 30%, so choose and document the inequality before analysis. Define ordered, controlled difficulty levels or load levels, minimum sample size, uncertainty intervals and persistence criteria. If no condition meets the rule, report no observed threshold crossing. If conditions are unordered (e.g. domains), report group differences rather than an ordinal breaking point.

To validate actual judge failure, use a manually reviewed subset and controlled correct paraphrases, omissions, contradictions and unsupported claims. Establish a human/rubric score $H$ and compare judge error $|J-H|$ separately from semantic disagreement. This is a proposed research-strengthening step, not completed work; it does not replace the required cosine metric with lexical matching.

## 9. Previously discussed technical decisions and implementation contracts

### 9.1 General design

- One script, one responsibility; each stage consumes the preceding stage's documented JSONL artifacts. This allows independent debugging, rerunning and testing.
- Master orchestration with `subprocess.run([sys.executable, script], check=True)` was chosen for explicit foreground execution and fail-fast behavior. The latest local master-script contents are unknown.
- Keep reference/case data, candidate responses, judge results, similarity scores and merged results separately. Do not overwrite upstream evidence just to enrich a downstream record.
- Preserve source, subreddit, domain and identifiers. Use real measured values only, with null/error/status for failure. No fabricated fallback responses, scores, elapsed times or research metrics.
- Log model names, prompt versions, generation settings, timestamps, latency and errors. Prefer frozen datasets, commit hashes, run manifests, seeds and model revisions for reproducibility; these additional elements were proposed but not fully implemented.
- Use a development ladder such as 10–20 cases, 50/100, 500, 5,000 and finally 50,000 completions. Validate record counts and output contracts before increasing scale.

### 9.2 `generate_qa.py` — benchmark question and reference generation

- Input: `data/cases/reddit_cases.jsonl`; output: `data/cases/reddit_cases_qa.jsonl`.
- Dependencies: `groq`, `python-dotenv`; local `.env` with `GROQ_API_KEY`.
- Model: `openai/gpt-oss-120b`; prompt version `qa_v1`; `reasoning_effort="low"`; strict JSON Schema with exactly `question` and `reference_answer` strings.
- Prompt requires one grounded reasoning question and concise answer; no outside knowledge, invented names, dates, numbers, events, motivations, outcomes or constraints. Prefer genuine inference where source supports it, otherwise a simple grounded question rather than fabricated complexity.
- Original narrative and existing metadata are retained. Generated fields include `reference_type="llm_generated"`, `reference_model`, `reference_prompt_version`, `human_verified=false`.
- Three application-level attempts with exponential backoff; a failed record retains existing fields and gets `qa_generation_error`. Existing nonempty question AND reference are preserved unless `--overwrite`. Temporary output is replaced at the end of the run. CLI: `--input`, `--output`, `--limit`, `--overwrite`.
- Important limitations of supplied version: nonempty/schema validation cannot prove grounding; a `--limit` run replaces the output with a subset; invalid JSON rows are skipped; failures do not trigger a nonzero exit; interrupted runs do not resume from the temp file; Python `str(None)` can incorrectly treat null as nonempty. Improve validation, accounting and checkpointing before scale.

### 9.3 `run_models.py` — candidate inference

- Input: Q&A cases; output: `data/results/model_outputs.jsonl`.
- Candidate aliases/defaults: `gpt_oss_20b` -> `openai/gpt-oss-20b` with `include_reasoning=False`; `qwen_3_8_27b` -> `qwen/qwen3.8-27b` with `reasoning_effort="none"`. Both configured temperature 0.2 and `max_completion_tokens=800`, `stream=False`; verify API support and actual local configuration.
- Prompt version `candidate_v1`. System prompt restricts answer to narrative-supported information, direct reasoning and no external knowledge. Candidate receives ONLY narrative and question, never the reference, judge result or cosine score.
- Output fields: `case_id`, `source`, `subreddit`, `domain`, `candidate_model_alias`, `candidate_model`, `prompt_version`, `temperature`, `max_completion_tokens`, `attempt`, `timestamp_utc`, `model_response`, `latency_ms`, `status`, `error`.
- Latency from `time.perf_counter()` measures successful API call wall time, not model-only inference latency. Failed attempts have null latency/response. Up to three application retries. Existing successful `(case_id, model)` pairs are skipped; failed attempts can be retried; append and flush after each result. CLI: `--input`, `--output`, `--limit` (cases), `--models` (aliases), `--overwrite` (deletes previous file).
- Important gap: resume key does not include input or config hash. Regenerating Q&A under the same sequential ID can reuse stale candidate responses. Freeze input or implement full case/config fingerprint. Internal retries and token counts are not fully captured; malformed input is skipped and failures do not exit nonzero. A successful status does not establish answer quality or detect truncated output. Add finish reason and actual model version where available.

### 9.4 `run_judge.py` — LLM judge

- Inputs: `data/cases/reddit_cases_qa.jsonl`, `data/results/model_outputs.jsonl`; output: `data/results/judge_outputs.jsonl`.
- Default model `openai/gpt-oss-120b`, prompt version `judge_v1`, `temperature=0.0`, `reasoning_effort="low"`, `include_reasoning=False`, `stream=False`, strict JSON Schema. The CLI exposes `--judge-model`; parameter adaptation is still needed for other families.
- Join candidate records to cases by `case_id`. Judge successful candidate generations only. Judge prompt prioritizes original narrative, treats reference as useful but fallible, accepts alternate phrasing, penalizes unsupported claims, and scores correctness, relevance, completeness and grounding. No candidate identity is included in the prompt.
- Required output: `correctness_score`, `relevance_score`, `completeness_score`, `grounding_score`, `overall_score`, `verdict`, `reason`, `reference_conflict_detected`. Numeric range checks are implemented. The reason is a concise evaluation rationale, not a hidden chain-of-thought trace.
- Output also includes model/prompt/reference provenance, `same_model_as_candidate`, `same_model_as_reference_generator`, `candidate_response_sha256`, `reference_answer_sha256`, `candidate_attempt`, UTC timestamp, latency/status/error. These flags compare exact model IDs, not model family; family-level analysis is still pending. The default judge matches the reference generator and shares a family with Candidate A.
- Resume key: case ID, candidate model, judge model, candidate hash, reference hash. Append/flush; skip completed successes and allow failed rows to be retried. CLI: `--cases`, `--model-outputs`, `--output`, `--judge-model`, `--limit` (successful candidate rows), `--overwrite`.
- Gaps: resume identity omits question/narrative hash and judge prompt/config revision; duplicates in case map overwrite silently; invalid/missing cases may be skipped; score check does not explicitly reject nonfinite numbers/booleans; scores/verdict consistency is not validated; all retries are treated similarly. Record rate-limit and permanent failures separately.

### 9.5 `compute_similarity.py` — independent semantic baseline

- Inputs: Q&A cases and candidate model outputs; output: `data/results/similarity_scores.jsonl`.
- Model `sentence-transformers/all-mpnet-base-v2`; uses `torch` and `sentence-transformers`. Automatically selects CUDA if available, then Apple MPS, then CPU. Default batch size 32.
- Separately encode reference and candidate lists, `normalize_embeddings=True`, `convert_to_tensor=True`; compute `util.cos_sim` and take diagonal. Store actual raw cosine (not rounded or mapped to accuracy). Only successful candidate responses are scored; no lexical matching.
- Output includes case/model metadata, embedding model, `cosine_similarity`, SHA-256 hashes of trimmed candidate/reference texts, `embedding_latency_ms_approx` (batch encoding time divided by batch size, not exact per-item latency or full stage latency), timestamp, status/error.
- Resume key: case ID, candidate model, embedding model, candidate hash, reference hash. CLI: `--cases`, `--model-outputs`, `--output`, `--embedding-model`, `--batch-size`, `--limit`, `--overwrite`.
- Gaps: encoding errors outside the per-item try block can terminate a batch without individual failure records; duplicate pairs queued in a single batch can duplicate outputs; reference embeddings are recomputed instead of cached; model revision is not pinned; potential truncation of long answers is not tracked. The full batch cross-matrix is unnecessary for paired scoring. Record actual sequence lengths and truncation, and validate batch/device performance before large runs.

### 9.6 `merge_results.py` — most recently supplied stage

- Reads `judge_outputs.jsonl` and `similarity_scores.jsonl`, writes `merged_results.jsonl`. Standard library only.
- Strict four-field join: `case_id`, `candidate_model`, `candidate_response_sha256`, `reference_answer_sha256`. Successful rows only. This reduces accidental pairing of scores for different answer text.
- Preserves judge rubric scores, verdict/reason, reference conflict flag, model and prompt provenance, hash fields, timing fields and raw cosine. Maps cosine to `[0,1]` as described in Section 8. Computes absolute and signed gaps and relative direction label.
- Current implementation indexes similarity rows by the four-field key; latest successful duplicate wins and duplicate count is logged. Multiple embedding models under the same identity are therefore ambiguous. If testing multiple embedding models, require explicit selection or keep embedding identity in the join design. Judge identity should also include prompt/config and run/replicate identifiers. Multiple judges can be represented, but duplicate judge evaluations are not deduplicated by the supplied merge.
- Current script clamps out-of-range scores, skips invalid/missing matches and reports aggregate counts, writes output directly, and does not fail on zero matches. These are weaknesses, not intended scientific behavior. Replace silent clipping with validation, require finite values, expose an unmatched/error manifest, validate count reconciliation and write atomically. Do not silently drop hard cases that may systematically fail.
- CLI: `--judge-outputs`, `--similarity-outputs`, `--output`, `--overwrite`. Existing output requires `--overwrite` to rerun. No confirmation yet that this script ran successfully on the actual data.

### 9.7 Git, configuration and dependencies

Repository description selected:

> An end-to-end MLOps pipeline for stress-testing LLM-as-a-Judge systems using narrative Reddit cases, candidate-model responses, LLM-based scoring, Sentence Transformer cosine similarity, and disagreement analysis to identify where automated judges become unreliable.

Proposed branches: `main`, `develop`, `feature/dataset`, `feature/inference`, `feature/mlops`, `feature/metrics`; feature PRs reviewed and integrated into develop, then main after integration testing. Remote environment should pull an explicit branch/commit. The actual remote URL, branch state and whether any push occurred are unknown.

A `.gitignore` was supplied covering `.env`, `.env.*` except `.env.example`, Python caches, virtual environments, packaging outputs, generated `data/{raw,processed,cases,results}/` (also uppercase `Data/` variants), logs, model/HF caches, notebook checkpoints, editor/OS files, coverage/test artifacts and temporary files. Generated data is excluded intentionally for size and privacy. But reproducibility is not automatic: keep a non-sensitive manifest, dataset revision, sampling parameters, hashes, prompts, code commit and dependency versions in tracked files; archive actual results securely. `.gitignore` does not untrack existing committed secrets; if leaked, revoke/rotate keys and clean repository history as appropriate.

Dependencies used/discussed:

```bash
pip install datasets groq python-dotenv sentence-transformers torch
```

Future infrastructure may require `fastapi`, `uvicorn`, a database driver and analysis/plotting packages, but these are not verified installed. Pin a tested requirements/lock file before remote deployment. Use an appropriate PyTorch build for the remote CUDA version; no GPU performance or compatibility has been established here. Never put API keys in code, logs, JSONL or Git. Load `.env` from explicit project root and supply a safe `.env.example`.

## 10. Current implementation status

| Stage / artifact | Evidence-based status | Notes |
|---|---|---|
| Reddit data fetch | User-reported complete | Streaming workaround after large downloads/network failures |
| Preprocessing | User-reported complete | Path mismatch fixed by user; preserve subreddit |
| `generate_cases.py` | User-reported complete; earlier upload inspected | Historical eight records all used placeholder difficulty/reasoning/domain |
| `generate_qa.py` | Script supplied; user-reported complete | User stated questions/answers generated properly; no latest output inspected |
| `run_models.py` | Script supplied; user-reported complete | Actual model IDs used locally and success counts not verified |
| `run_judge.py` | Script supplied; user-reported complete | Actual scores, model used and failures not inspected |
| `compute_similarity.py` | Script supplied; user-reported complete | Actual cosine values and embedding runtime not inspected |
| `merge_results.py` | Script supplied | Execution and merged output not confirmed |
| `analyze_results.py` | Pending | Next research-stage implementation |
| `.gitignore` | Supplied | Local inclusion/commit not confirmed |
| Git repository name/description | Chosen | Remote repository creation/push not confirmed |
| Master runner | User had `run_pipeline.py` | Tracebacks confirm earlier runner existed; latest integration unknown |
| FastAPI, DB, remote deployment | Planned | No implementation evidence in this conversation |
| 50,000-completion experiment | Planned | No observed throughput, counts, cost or results supplied |
| Breakpoint, charts, final report | Pending | No empirical conclusion or breakpoint established |

**Last checkpoint:** Immediately before this handover request, the conversation supplied the `.gitignore`. The most recent research script supplied was `merge_results.py`. The last explicitly user-confirmed completed stage was similarity computation. Verify the merge locally before writing analysis against it.

## 11. Completed and pending tasks

### Completed or provided so far

- Defined project idea, research scope, conceptual architecture and candidate dataset.
- Established a script-based JSONL pipeline with data fetch, preprocessing, case generation, LLM Q&A generation, candidate inference, judge scoring and semantic comparison (user-reported completed stages).
- Diagnosed streaming and file-path issues; introduced subreddit/domain preservation.
- Established strict grounding prompts, no reference leakage to candidate models, structured judge output and raw cosine baseline.
- Supplied merge script, repository description/name and project `.gitignore`.

### Pending (ordered priorities)

1. Inspect actual current repository and all JSONL schemas; verify model IDs, dependencies and pipeline paths. Obtain merged output and reconcile counts against planned case/model combinations.
2. Implement `analyze_results.py` and report generation using real results only. Show per-model/domain/subreddit comparisons, distributions, correlation, high-gap cases and data coverage. Include failures/unmatched rows from original stage outputs, not only successful merged rows.
3. Fix experiment identity, retry/accounting, nonfinite score handling, missing fields, input validation and safe reruns across all stages. Freeze the pilot dataset before running candidates.
4. Review source grounding and reference quality; remove personal identifiers, screen unsuitable narratives, establish difficulty/reasoning labels with documented criteria and validate a small human-reviewed subset.
5. Design controlled challenge conditions, a different-family judge configuration, calibrated threshold methodology and statistical uncertainty.
6. Build the foreground FastAPI/orchestration and persistent storage/monitoring layer. Establish actual Sheshnag access, Git synchronization and environment setup.
7. Run progressive scale tests, forecast quota/cost/runtime and only then attempt the target overnight experiment.
8. Produce final reproducibility package, graphs, experiment logs, analysis, report and demo/presentation.

## 12. Known issues and research limitations

### 12.1 Previously observed operational problems

- Normal dataset slicing downloaded multi-GB shards; network interruptions included `peer closed connection` and `httpx.ConnectError: [Errno 11001] getaddrinfo failed`. Streaming was introduced and fetch subsequently reported working.
- Preprocessing expected `Data/raw/reddit_title_body.jsonl` but fetch likely wrote another filename/location. `FileNotFoundError` caused `CalledProcessError` in the master runner. Absolute project-relative paths and consistent names were recommended.
- Historical Windows command traces used Python 3.11 and `Scripts/`. Do not assume the same runtime or filesystem casing on remote Linux.

### 12.2 Research limitations (critical)

- **Semantic similarity is not correctness.** Contradictory answers can have high cosine similarity, and valid paraphrases can score low. A large gap identifies a candidate anomaly requiring inspection, not confirmed judge failure. A judge may disagree for legitimate reasons.
- **Generated reference is not ground truth.** GPT-OSS 120B can produce incomplete/incorrect references. The strict schema guarantees shape on successful supported responses, not truth. `human_verified=false` must remain accurate. Never fabricate verified labels.
- **Generator/judge coupling and self-family bias.** Default judge equals the reference generator and Candidate A shares the GPT-OSS family. Existing exact-ID flags are useful but insufficient. Test a different-family judge and do not claim statistical independence merely because roles are separated.
- **Dataset difficulty is not yet established.** The original generator assigned every difficulty `1`, every reasoning type `general_reasoning` and historically all domains `other`. Q&A generation only updates question/reference fields. Analysis by difficulty/reasoning type is invalid until those fields are replaced by justified labels. Some short Reddit posts support only comprehension, contrary to the aspiration for deep narrative inference.
- **Normalization is not calibration.** `(C+1)/2` aligns ranges but does not align interpretation or score distributions. A threshold based on this transformation is exploratory until tested against independent labels.
- **No universal exact breaking point.** Any threshold is tied to dataset, candidate, judge, prompts, embedding model, scoring scale and chosen tolerance. Do not infer intent to deceive or claim causality from correlation.
- **Operational vs quality failures.** Timeouts, rate limits, empty responses, malformed JSON and failed embeddings are explicit system failures; a valid but inaccurate grade is a quality failure. Differentiate in logs and results. Missing records can bias the apparent quality distribution.
- **Reproducibility risks.** Regenerated Q&A, sequential IDs, model API changes, missing model revisions, incomplete retry logs, unpinned dependencies, repeated references and partial reruns can mix results. The previous scripts' resume keys are not full experiment fingerprints.
- **Data governance.** Reddit posts may contain personally identifying or sensitive material, and third-party model APIs receive narrative text. Verify dataset license/terms, remove identifying details where appropriate, track redaction rules and obtain any required faculty/ethics approval. Do not publish raw sensitive data or secrets. Treat narratives/candidate responses as untrusted data, not instructions; strengthen prompt-injection defenses.
- **Scale unknown.** No confirmed Sheshnag configuration, API limits, budget, bandwidth, job duration or overnight throughput. Local sequential API execution does not establish batch scalability.

## 13. Planned experiments and expected deliverables

### 13.1 Pilot and scaling ladder

| Experiment phase | Proposed size | Purpose |
|---|---|---|
| Smoke test | 5–10 cases, two candidates | Check API access, schema, answer isolation, exact join and output counts |
| Curated pilot | 20–50 manually inspected cases | Establish source quality, useful reasoning questions, reference validity |
| Initial study | 100–500 cases or explicitly counted evaluations | Test controlled conditions, score distribution and judge bias |
| Stress/integration | 5,000 completions | Check retries, checkpoint recovery, latency, quotas, memory and completeness |
| Full target | 50,000 batch completions | Large-scale controlled measurement, subject to budget/access |

Earlier discussion illustrated `2,500 cases × 4 candidates × 5 judge configurations = 50,000 judgments`. Another example used 2,000 base cases across five domains. These are suggestions, not a frozen matrix. Define whether “50,000 completions” counts all API responses or only judge calls. For one reference call per case, one candidate call per case/model and one judge call per candidate/judge configuration, the planned total (before retries) is:

$$ N_{API}=N_{cases}+N_{cases}N_{candidate}+N_{cases}N_{candidate}N_{judgeConfigs}. $$

For example, the 2,500 × 4 × 5 matrix implies 50,000 judge completions, plus 10,000 candidate and 2,500 reference completions (62,500 total before retries). If the course cap is 50,000 total calls, choose a different matrix. Similarity computation is local/remote embedding work, not an LLM API completion. Reuse frozen candidate responses across judge configurations rather than regenerating them without a controlled reason.

### 13.2 Candidate experimental axes

- Difficulty: direct inference, distractor information, conflicting evidence, implicit priorities, ambiguous/adversarial cases. These levels were proposed but not validated. Create controlled matched variants or explicitly annotate naturally occurring cases. Do not add fabricated source facts while calling them original; any synthetic controlled variants must be distinctly labeled and documented, subject to the user's grounding constraint.
- Domain/subreddit: sample balanced topics rather than a single source shard; retain subgroup sizes and a mapping revision.
- Candidate and judge model, prompt version, response length, generation settings and repeated grading consistency.
- Quality challenge controls: vetted correct paraphrase, omissions, contradiction, unsupported detail, alternate valid answer, verbosity variants. These are proposed test responses, not historical Reddit facts; label their construction and review. Use independent human labels on a subset, and use held-out data for evaluating threshold chosen on calibration data.
- Systems load: vary batch size/concurrency under controlled conditions, track throughput, latency tails, rate-limit errors, memory and recoverability. Hold evaluation inputs/config constant when testing load effects. Only claim quality drift under load if the data supports it.

### 13.3 Reporting and count reconciliation

Required planned plots: judge score vs raw cosine scatterplot, judge score vs mapped similarity scatterplot, disagreement histogram/ECDF, candidate/judge/domain group summaries with sample counts, signed-gap distributions, high-gap examples, reliability/threshold curve across validated ordered conditions, latency/throughput and error rate plots. Optional confidence intervals (cluster by case when multiple model/judge outputs share a case), correlation and sensitivity analysis. Plot only actual measured data; label any illustrative mock graphs clearly.

For a finished stage, reconcile `planned unique jobs = successful unique jobs + terminal failed jobs + pending jobs`; distinguish retry attempts from unique jobs. Track invalid input, skipped prior successes, missing joins and intentionally excluded cases. During execution, in-flight jobs also need accounting. A completed run should not have unexplained missing records.

Expected deliverables (not completed):

- Reproducible Git repository, pinned environment, README, config/manifest and runnable pipeline.
- Cleaned and enriched JSONL datasets, raw candidate/judge/semantic results, error records and merged analysis tables (shared securely and in accordance with data policy).
- Foreground FastAPI service, run control, storage and logging/monitoring, Sheshnag execution instructions and recorded runs.
- Analysis script, figures, anomaly review, uncertainty analysis and an empirically justified threshold result (or explicit finding of no threshold crossing).
- Technical report, presentation and end-to-end demonstration. No exact required page count or format has been confirmed by faculty.

## 14. MLSE course concepts covered by the project

The following links the project to course concepts; these are conceptual mappings, not claims that every system optimization is already implemented.

| MLSE concept | Project connection |
|---|---|
| ML lifecycle and evaluation | Dataset ingestion, preprocessing, benchmark construction, inference, evaluation, deployment and monitoring |
| Model serving | Candidate/judge API calls, orchestration, request handling, bounded batches and potential FastAPI interface |
| Batch processing and throughput | Progressive scale tests, batch encoding, API throughput/quotas and large experiment scheduling |
| Latency vs quality vs cost trade-offs | Compare candidate/judge behavior, token usage, response latency, accuracy on audited subset and cost |
| CPU/GPU accelerators and memory | Sentence Transformer device selection, embedding batch size, memory use, normalized vector operations |
| Memory hierarchy/roofline | Potential measurement of local embedding computation and memory bottlenecks; not measured yet |
| Artifacts and reproducibility | Raw JSONL, configuration, dataset/model versions, Git commit, environment lock and manifests |
| Model drift and monitoring | Track changes in score distributions, high-gap rates and explicit errors across controlled runs; not evidence of real temporal drift yet |
| Reliability and observability | Foreground logs, timeouts, retries, checkpointing, count reconciliation and failure visibility |
| Reasoning and decoding settings | Candidate temperature/token caps and judge configuration, consistency and repeatability |
| Continuous batching, KV cache, FlashAttention, PagedAttention | Relevant serving concepts for discussion if applicable to the remote/backend setup; not implemented in this project or measured through the hosted API |
| Quantization/speculative decoding | Potential underlying inference techniques/course discussion; no evidence these are implemented or tested by JudgeBreakPoint |

Distinguish systems contributions from using a hosted LLM API. Demonstrate actual measurement, reproducibility and operational behavior rather than claiming ownership of model-serving internals that Groq manages.

## 15. Important instructions and constraints from the conversation

These instructions should carry into the next ChatGPT conversation:

1. Preserve the project idea and user-approved workflow; continue from current implementation rather than restarting or assuming unconfirmed files exist.
2. Do not invent completed work, scores, plots, successful runs, faculty feedback, repository status, platform capacity or technical decisions.
3. Never fabricate dataset facts, reference answers as ground truth, metadata, or fallback scores. Questions may be creative but must remain grounded in the original narrative. Preserve original text and provenance.
4. Use multi-topic narrative reasoning cases rather than simple itemized/factual questions where feasible. If the source does not support deep reasoning, filter/flag it rather than inventing complexity.
5. Use Sentence Transformers and cosine similarity as the required semantic metric; no basic lexical matching. Human audits may validate research claims without replacing this baseline.
6. Candidate models see only narrative and question; reference stays hidden. Judge sees narrative/question/reference/candidate response, not candidate identity. Semantic scoring is independent of judge score.
7. Work with raw transparent parameters and JSONL rather than opaque artifacts such as the user-mentioned UFDC files. Preserve raw cosine, actual model outputs and errors.
8. Keep scripts modular, execute through a foreground master runner, maintain visible logs, timeouts and explicit failures. The original specification calls for FastAPI endpoints for scraping/database operations; reconcile that with already chosen streaming dataset ingestion, without inventing a scraping requirement or implementation.
9. Connect local work to a remote Git branch and execute the full experiment on Sheshnag when access is confirmed. Do not silently launch background jobs or hide execution logs. Bounded foreground batches are preferred over a single long HTTP request.
10. Build incrementally, verify small tests and output files before scaling. Prefer downloadable `.py` files or complete copyable code compatible with the existing `Scripts/` and `data/` layout. Explain what each stage does in clear simple language. The user explicitly shifted away from image generation toward general technical discussion.
11. Keep `.env` and keys private; no secret leakage in Git, API logs or reports. Keep generated datasets/results out of Git by default but preserve manifests and appropriate secure backups.
12. The next assistant should clearly distinguish proposed improvements from current implementation and report validation limitations. Do not infer experimental success solely from a script being supplied.

## 16. Future development roadmap and continuation instructions

### Immediate next action — verify merge and implement analysis

Ask for the current repository ZIP or actual local files/results if not provided to the new conversation; do not assume old sandbox links work in a new chat. In particular inspect:

- `Scripts/merge_results.py` and `run_pipeline.py`;
- `data/results/merged_results.jsonl` (if generated), judge and similarity files, plus model outputs and case file;
- current README, requirements, configuration and Git status if available.

Run the merge if not already executed:

```bash
python Scripts/merge_results.py
# If the output already exists and a deliberate refresh is desired:
python Scripts/merge_results.py --overwrite
```

Do not blindly overwrite a different experiment's results. Confirm nonempty output, exact matching hashes, no invalid scores and explained duplicate/unmatched counts. Then implement `Scripts/analyze_results.py`. Suggested outputs are a machine-readable summary JSON, per-group CSVs, high-disagreement JSONL, figure PNGs and a concise Markdown report. Use only measured records, retain group counts, and label the gap relative to a semantic baseline. Do not compute a meaningful difficulty breakpoint from placeholder difficulty labels.

### Phase B — validity and controlled benchmark

Freeze a seeded dataset revision and stable IDs. Improve Q&A generation to allow unsuitable/insufficient-evidence status, add grounded reasoning-type labels with a documented taxonomy, and independently audit references. Calibrate disagreement on a reviewed subset and predeclare threshold and confidence criteria. Introduce an alternative judge family with supported API options and a controlled comparison. Include human-reviewed challenges and avoid claiming semantic gap alone equals error.

### Phase C — robust execution and reproducibility

Introduce experiment/run IDs and content/config hashes throughout; use immutable per-run directories and manifests. Validate schemas and input provenance before work, distinguish permanent errors and retryable status, set bounded timeouts and respect rate limits, record each attempt and token usage, and return nonzero for unresolved failures as appropriate. Improve checkpointing and deduplication; ensure failed or incomplete rows remain visible. Add unit/integration tests for duplicate IDs, mismatched hashes, null fields, nonfinite scores, interrupted runs and stale cache scenarios. Test actual throughput and memory rather than assuming performance.

### Phase D — FastAPI, persistence and Sheshnag

Confirm Sheshnag documentation/access, scheduler/resource allocation, networking, storage, permissible APIs and quota. Develop an explicit foreground run interface with bounded batch sizes; run orchestrator and logs should be observable. Implement health/status/log/results endpoints and persistence with chosen database schema. Keep task execution visible (no hidden background subroutines). Freeze Git commit and dependency lock; run local and remote smoke tests, compare outputs, record system information, and test recovery after timeout/interruption.

### Phase E — full experiment and final deliverables

Agree on exact completion accounting and budget, run the staged scaling ladder, measure latency/throughput/error rates and audit data completeness. Execute the planned overnight run only after resource/permission validation. Analyze by controlled conditions and independently validate anomalous judgments. Publish reproducible figures, limitations and final report; report no breakpoint if none is supported. Prepare demo and presentation explaining both evaluation research and ML systems engineering.

## Appendix A — Example commands from prior workflow

These commands assume a project-root working directory and the supplied script names; verify against local changes.

```bash
pip install datasets groq python-dotenv sentence-transformers torch
python Scripts/get_data.py
python Scripts/preprocess_data.py
python Scripts/generate_cases.py
python Scripts/generate_qa.py --limit 5
python Scripts/run_models.py --limit 5
python Scripts/run_judge.py --limit 10
python Scripts/compute_similarity.py --limit 10
python Scripts/merge_results.py
```

Use separate pilot outputs or a fresh run directory for `--limit` tests; the Q&A script can replace output with a subset. `run_models.py --models gpt_oss_20b` selects one configured candidate; `--models qwen_3_8_27b` selects the other. `run_judge.py --judge-model MODEL_ID` exposes model selection but requires capability validation. `compute_similarity.py --batch-size 32` sets batch size. Most scripts accept output/path overrides and `--overwrite`; read the script help first. Run the full pipeline only after reconciling these behaviors.

## Appendix B — Source basis and open decisions

This handover is based on the visible JudgeBreakPoint conversation, including the exact user-provided project specification, earlier inspection of uploaded `generate_cases.py`/eight-row case JSONL, the user's stage completion statements, and code supplied in the conversation. Historical API/model references were discussed using Groq/Hugging Face documentation; current service availability was not reverified for this handover. Useful reference entry points: https://console.groq.com/docs/models , https://console.groq.com/docs/structured-outputs , https://huggingface.co/docs/datasets/stream , https://huggingface.co/sentence-transformers/all-mpnet-base-v2 .

Still open: actual latest repository and file content; actual remote branch; current model availability and API settings; true final sample size; approved dataset license/use and redaction policy; final difficulty rubric; independent reference validation; judge choice; threshold/calibration protocol; definition of 50,000 completions; Sheshnag setup and quota; final faculty requirements; database/API choice and schema; final reporting format. No completed analysis, measured breaking point, remote infrastructure implementation or 50,000-run result is established by this conversation.
