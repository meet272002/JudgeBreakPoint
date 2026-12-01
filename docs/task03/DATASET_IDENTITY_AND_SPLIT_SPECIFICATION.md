# Dataset identity and experimental partitions

benchmark-manifest-v1 records source dataset/revision, seed/sampling metadata, preprocessing and taxonomy/rubric/privacy versions, source count/exclusion counts in the preprocessing/sampling descriptors, eligible count, sorted content hash, stable case index, context/reference hashes, source/duplicate groups, annotation pending status, creation time and code descriptor. prepare_dataset records a working-source hash; code/timestamp descriptors are outside the deterministic identity. Acquisition-specific sampling/accounting remains in the separate acquisition manifest and must be retained with a real pilot.

Canonical sorted JSON + SHA-256 yields a stable dataset manifest ID. Creation time, annotation evidence/provenance, existing manifest references and split overlay do not enter the snapshot content hash. Same inputs/configuration preserve identities across order changes; legacy case IDs remain order-dependent but stable content fingerprints do not. The manifest index is digest-verified, counts and unique case fingerprints checked. Narrative/question/reference mutation changes frozen content/context/ref bindings. Freeze final QA before collecting reviews; annotations are a separate immutable overlay, not a reason to alter actual candidate request payloads.

Partitions use seed 635 and deterministic group-hash thresholds: development 20%, calibration 20%, held-out 60% in expectation, not exact quotas. Union-find joins shared source IDs and normalized duplicate groups, including transitive links, before assignment. Human review is an explicit development-only overlay of up to 40 cases. It is not a fourth disjoint experimental split. Source/normalized duplicates cannot cross main partitions; exact assertions and regression checks cover this. This cannot detect all paraphrases/crossposts when upstream IDs are absent. Review connected narratives locally before release, maintain a source-group registry, and freeze the dataset before comparisons; adding cases can change connected components and must create a new frozen plan.

Report counts, heuristic domains and overlap checks per split; difficulty balance is NOT CLAIMED until labels are genuinely reviewed. Annotation coverage is zero now. No held-out material should tune prompts, thresholds, rubrics or hyperparameters. A review selected only from development is not representative reliability evidence for held-out data.

| Future scale | Cases | Candidate generations with 2 candidates and 1 repeat | Judge completions with 1 judge | QA completions if new QA required |
|---|---:|---:|---:|---:|
| Smoke | 10 | 20 | 20 | 10 |
| Curated pilot | 100 | 200 | 200 | 100 |
| Medium | 1,000 | 2,000 | 2,000 | 1,000 |
| Large | 10,000 | 20,000 | 20,000 | 10,000 |
| Final workload interpretation | 25,000 | 50,000 | 50,000 | 25,000 |

The final row is a planning example of 50,000 candidate completions, not a claim that 50,000 total service calls or cases are authorized. Counts multiply by candidate count, repeats and judges; QA is separate. PM must define the intended 50,000-completion denominator, approve costs/governance/review/splits and authorize any future live work. Nothing in this table was executed.
