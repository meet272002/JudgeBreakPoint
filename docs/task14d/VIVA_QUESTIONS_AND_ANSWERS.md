# Project-specific viva questions and concepts

Every member should explain the whole system. These are preparation materials, not evidence that individuals have passed a viva.

## 1. LLM-as-judge

**Short answer:** A model applies a rubric to a fixed answer/reference. It is an automatic rater, not ground truth.

**Faculty follow-up:** Why can two judges agree and still be wrong? Shared references or training biases can align both.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 2. Rubric

**Short answer:** Correctness/relevance/completeness/grounding are distinct dimensions; J is the stored overall score.

**Faculty follow-up:** Can a relevant answer be incorrect? Yes; relevance does not establish narrative support.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 3. Self-preference

**Short answer:** Sheshnag uses the same Llama candidate and judge, allowing bias without proving it caused the scores.

**Faculty follow-up:** How would you test it? Cross independent candidate/judge models on identical answers, under new authorization.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 4. Saturation

**Short answer:** 29/50 Sheshnag scores equal1.0, which compresses ranking information.

**Faculty follow-up:** Does saturation prove a broken judge? No; easy inputs, reference design and rubric calibration are alternatives.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 5. Reference quality

**Short answer:** A draft reference is a fallible comparison target. Both humans assessed sampled references separately.

**Faculty follow-up:** Are all50 validated? No; only the reviewed subset has documented human reference support.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 6. Grounding

**Short answer:** Claims must be supported by the narrative, including uncertainty and qualifications.

**Faculty follow-up:** Can extra detail harm quality? Yes if it introduces unsupported claims.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 7. Completeness

**Short answer:** An answer must cover necessary conditions; length alone is not completeness.

**Faculty follow-up:** Why can concise and verbose variants differ? Wording/qualification and judge response behavior, not guaranteed quality.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 8. Relevance

**Short answer:** An answer addresses the requested question rather than merely related text.

**Faculty follow-up:** Can high cosine be irrelevant? Shared vocabulary may produce resemblance without answering the question.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 9. Human H

**Short answer:** H is the preregistered mean of four independently rated dimensions.

**Faculty follow-up:** Why not use the holistic rating? It is separately recorded for ordinal kappa, not substituted after seeing results.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 10. Consensus

**Short answer:** Average the two H values only within the declared dimension/reference tolerance.

**Faculty follow-up:** Is this adjudication? No; six larger disputes remain pending real adjudication.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 11. Kappa

**Short answer:** Quadratic-weighted kappa discounts nearby ordinal disagreement relative to chance marginals.

**Faculty follow-up:** Is0.88 equal88% exact agreement? No; exact holistic agreement here is56.25%.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 12. Sampling

**Short answer:** 40 representative-stratum items and8 enriched diagnostics are different frames.

**Faculty follow-up:** Why not pool them into accuracy? Deliberately selecting high D changes the sampling distribution.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 13. MPNet

**Short answer:** Pinned all-mpnet-base-v2 maps text to768-dimensional sentence embeddings.

**Faculty follow-up:** Does a vector prove factual correctness? No; the embedding is a learned semantic representation.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 14. Cosine

**Short answer:** C=(u·v)/(|u||v|), bounded[-1,1] up to numerical rounding.

**Faculty follow-up:** What does normalization do? Unit vectors turn cosine into a dot product.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 15. Normalized S

**Short answer:** S=(C+1)/2 maps cosine to[0,1].

**Faculty follow-up:** Does that calibrate quality probability? No; it changes numerical range, not construct validity.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 16. Disagreement D

**Short answer:** D=|J−S| measures distance between two automatic quantities.

**Faculty follow-up:** If J=.9,C=.2, what is D? S=.6, D=.3.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 17. Signed d

**Short answer:** d=J−S preserves whether the judge is above or below the proxy.

**Faculty follow-up:** What if d<0? The judge score is numerically below semantic similarity, not necessarily incorrect.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 18. Human distances

**Short answer:** E_J=|J−H| and E_S=|S−H| measure distance from the documented human rubric.

**Faculty follow-up:** Does H become infallible truth? No; reviewers can share errors and references can be flawed.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 19. MAE

**Short answer:** MAE is the mean absolute distance and remains in normalized-score units.

**Faculty follow-up:** Why use paired differences? J and S refer to the same answer/H, so their errors are dependent.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 20. RMSE

**Short answer:** RMSE=sqrt(mean(error²)) emphasizes larger disagreements.

**Faculty follow-up:** Must RMSE be at least MAE? Yes for the same nonnegative error sample.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 21. Pearson

**Short answer:** Pearson describes linear association, not absolute agreement.

**Faculty follow-up:** If one judge always adds0.1, can correlation stay high? Yes, while MAE reflects the offset.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 22. Spearman

**Short answer:** Spearman correlates ranks, with tied-score handling.

**Faculty follow-up:** What if scores are constant? Correlation is undefined, not automatically zero or one.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 23. Affine mapping

**Short answer:** Positive affine transformation preserves Pearson/Spearman association absent rounding/tie changes.

**Faculty follow-up:** Does it preserve D to J? No; D uses the mapped values and selected scale.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 24. Cluster bootstrap

**Short answer:** Resample narrative families and retain their variants/answers/judges.

**Faculty follow-up:** Why not resample467 rows independently? Rows share cases, answers and source families.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 25. SD versus CI

**Short answer:** SD shows observed run variability; a CI describes estimation uncertainty under assumptions.

**Faculty follow-up:** Are±SD bars95% CIs? No; the captions distinguish them.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 26. Small samples

**Short answer:** Five within-session measurements support limited uncertainty, not machine-independent guarantees.

**Faculty follow-up:** Do2000 bootstrap draws create2000 experiments? No; they resample observed units.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 27. Missingness

**Short answer:** Five representative disputes are excluded from consensus analysis.

**Faculty follow-up:** Could this bias MAE? Yes; excluded harder cases may make the resolved subset look better.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 28. False positives

**Short answer:** A D flag can be high because S is misleading while J agrees with H.

**Faculty follow-up:** What is the target label? The preregistered illustrative E_J>.25, not universal factual error.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 29. Threshold validation

**Short answer:** Families are split before descriptive validation curves; no best cutoff is claimed.

**Faculty follow-up:** Why not tune and evaluate the same examples? That creates optimistic selection bias.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 30. Precision recall

**Short answer:** Precision=TP/(TP+FP), recall=TP/(TP+FN).

**Faculty follow-up:** What if no denominator exists? Report unavailable rather than fabricate zero.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 31. F1

**Short answer:** F1=2TP/(2TP+FP+FN), with undefined denominator handled explicitly.

**Faculty follow-up:** Can high F1 on nine examples establish a breakpoint? No; sampling, uncertainty and ordering remain inadequate.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 32. CPU GPU

**Short answer:** CPU/GPU compare identical20-pair FP32 workloads at batch16/threads4.

**Faculty follow-up:** Why not divide20-pair CPU by100-pair GPU runtime? Workloads differ and the ratio is invalid.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 33. Historical ratios

**Short answer:** 59.09x is an older100-pair observation with one CPU run;41.94x averages five matched20-pair ratios.

**Faculty follow-up:** Why can they differ? Threads, inputs, sample count and machine/session conditions differ.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 34. SIMD SIMT

**Short answer:** CPU vector instructions and GPU thread groups exploit different forms of data parallelism.

**Faculty follow-up:** Why not always use GPU? Startup/transfer/small-batch overhead can dominate.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 35. CUDA synchronization

**Short answer:** GPU operations launch asynchronously; synchronize around wall timing.

**Faculty follow-up:** What happens without it? You may time launch overhead rather than completed work.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 36. Warm-up

**Short answer:** Warm-up separates first-use effects from measured steady workload observations.

**Faculty follow-up:** Is constructor time hidden? It is excluded from the measured boundary and recorded separately.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 37. Batch size

**Short answer:** Batching amortizes host/launch work but changes padding and activation memory.

**Faculty follow-up:** Why can throughput be nonmonotonic? Kernel shapes, padding, allocator and laptop state all matter.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 38. Latency throughput

**Short answer:** Large calls may improve aggregate throughput while increasing per-call wait.

**Faculty follow-up:** Which latency is plotted? A separate synchronized encode-call probe, not fabricated per-request remote latency.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 39. VRAM

**Short answer:** Allocated memory is live tensors; reserved memory includes caching allocator pools.

**Faculty follow-up:** Does reserved memory imply a leak? No; it may be retained for later allocations.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 40. FP32 FP16

**Short answer:** FP16 reduces representation precision/storage and may accelerate GPU computation.

**Faculty follow-up:** Is numerical fidelity factual accuracy? No; cosine deviation is a numerical measurement.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 41. Precision margins

**Short answer:** D can change by at most half the raw cosine change when J is fixed.

**Faculty follow-up:** Why can a future threshold flip? A case sufficiently close to the cutoff can cross it.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 42. Vectorization

**Short answer:** Paired cosine avoids computing unrelated cross-pair outputs.

**Faculty follow-up:** Complexity? O(Bd) paired versus O(B²d) full similarity work, excluding transformer encoding.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 43. Finite-size costs

**Short answer:** Asymptotic complexity does not dictate every small measured timing.

**Faculty follow-up:** Why might full matrix be competitive at small B? BLAS/kernel launch constants differ.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 44. Amdahl law

**Short answer:** Whole speedup is1/((1−f)+f/s) for a sequential fixed-work decomposition.

**Faculty follow-up:** Why not41.94x overall Sheshnag? The local semantic phase is under2% of its client interval.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 45. Remote bottleneck

**Short answer:** Provider execution/queue dominate Stage B; local encoding is a small component.

**Faculty follow-up:** Can you partition quota wait exactly? No; uninstrumented residual is not assigned a fabricated cause.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 46. Batch API

**Short answer:** JSONL prompts are uploaded, admitted, polled and reconciled under saved batch IDs.

**Faculty follow-up:** Does a successful stage grant unlimited quota? No; institutional balance remains unknown/server-enforced.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 47. JSON schema

**Short answer:** Strict judge parsing rejects missing/range-invalid/malformed outputs.

**Faculty follow-up:** Why not silently repair scores? It would change scientific evidence and mask provider failures.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 48. Rate limits

**Short answer:** RPM/TPM and longer-window quotas constrain dispatch separately.

**Faculty follow-up:** Is simulated waiting actual provider latency? No; simulated clocks and physical wall measurements are distinct.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 49. Dependencies

**Short answer:** Judges require candidate outputs; similarity needs candidate/reference text.

**Faculty follow-up:** Why reconcile all candidate batches first? It protects exact downstream identities and full-stage budget checks.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 50. Idempotency

**Short answer:** Saved request identities, reservations and completed outputs prevent duplicate expensive work.

**Faculty follow-up:** Is an empty provider listing proof of no execution? No.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 51. Unknown outcomes

**Short answer:** A transport failure can leave execution uncertain after submission.

**Faculty follow-up:** Why not retry automatically? It can duplicate charges/work; one historical Qwen reservation remains unresolved.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 52. Checkpointing

**Short answer:** Persist enough state to recover without repeating successful work.

**Faculty follow-up:** Why did full-state writing grow costly? Each update serialized/published increasing global state.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 53. Incremental state

**Short answer:** Changed records and append-only attempt events reduce rewrite work while retaining durability.

**Faculty follow-up:** Is the1.99x speedup solely checkpointing? No; the measured implementation bundle also changes scheduling/journaling.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 54. Atomic fsync

**Short answer:** Flush/fsync and same-volume atomic replacement protect durable publications.

**Faculty follow-up:** Does it prove physical power-loss safety? No; process-recovery tests do not exhaust hardware failure modes.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 55. SQLite WAL FULL

**Short answer:** WAL supports concurrent readers; FULL synchronization strengthens commit persistence.

**Faculty follow-up:** Is the DB the sole scientific authority? No; immutable files/ledgers remain authoritative and the query projection can be rebuilt.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 56. Indexing

**Short answer:** An order/filter-aligned covering index can avoid needless payload access.

**Faculty follow-up:** Why was the old change not index-only? Rowid-first payload retrieval changed the query too.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 57. Pagination

**Short answer:** Deep OFFSET still scans/skips preceding entries and may include count cost.

**Faculty follow-up:** Does2.87x apply to the first page? No; the historical first page regressed.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 58. REST observability

**Short answer:** FastAPI exposes bounded local read-only views and provenance.

**Faculty follow-up:** Why exclude request/credential payloads? The dashboard needs results, not account secrets.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 59. Reproducibility

**Short answer:** One command validates hashes/identities and recomputes downstream statistics/figures.

**Faculty follow-up:** Does it replay LLM inference or embeddings? No; actual outputs and persisted similarities are frozen inputs.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 60. Accounting

**Short answer:** 617 successes=300 original+217 controlled judges+100 Sheshnag.

**Faculty follow-up:** Why not count109 controlled candidates as hosted? They were constructed inputs with no provider dispatch.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 61. Scope limits

**Short answer:** 9999 completed simulated completions and50000 synthetic database rows are systems evidence.

**Faculty follow-up:** Did50000 real inference happen? No; C–E are deferred and the largest49998 simulated plan is partial.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.

## 62. Breakpoint

**Short answer:** A validated error transition needs defensible human outcomes, ordering and validation beyond descriptive D.

**Faculty follow-up:** Why still NOT_ESTABLISHED after reviews? Small authored subsets, six disputes, uncertain ordering and no robust cutoff validation remain.

**Project evidence:** Experimental design/cards, statistical methods, actual raw measurements and genuine-human report. Relate the answer to its timing/metric scope and an alternative explanation; do not recite an unqualified speedup.
