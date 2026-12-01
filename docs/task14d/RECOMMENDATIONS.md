# Evidence-based recommendations and limits

1. Use a tested FP32 GPU batch configuration from the five-run batch curve for this pinned model/input distribution. Choose latency or throughput deliberately; reserved VRAM alone is not live tensor demand. Do not claim a universal best batch.
2. FP16 is an optional local performance trade-off only after accepting the observed numerical deviation and testing the actual decision margins. Zero changes at D0.2 on200 frozen decisions is not proof of factual equivalence or stability on other texts.
3. Treat D as review workload, not judge-error probability. On the resolved representative subset, all three judges have lower observed MAE to H than S. Retain family CIs and the small/missing strata; do not extrapolate to population accuracy.
4. Obtain genuine adjudication only for the six listed disputes. Keep reviewer-mean consensus distinct from adjudicated ground truth. Do not retrofit a threshold to these cases and claim validation on the same examples.
5. Retain incremental durable state, append-only attempts, fsync and WAL/FULL guarantees. Five paired runs support the combined optimization, not removal of crash/unknown safeguards. Never retry uncertain provider outcomes automatically.
6. Use index-aligned, rowid-first payload retrieval where it preserves required filters/order/count consistency. The historical2.87x deep-page result and new warm-query curves do not imply improvement for every small/first-page query; no cold-cache guarantee exists.
7. Prioritize provider scheduling/availability for the actual hosted pipeline. Stage B's local semantic fraction is under2%; local41.94x does not imply whole-stage41.94x. No hosted expansion is authorized here.
8. Preserve the50,000 target as unmet future work.617 successes include100 Sheshnag;9999 completed simulations and50000 synthetic database records are separate engineering evidence. Stages C–E and TASK15A remain deferred.
