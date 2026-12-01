# Breakpoint protocol and current eligibility

TASK13 decision: **NOT_ESTABLISHED**. Reasons: **INSUFFICIENT_VALIDATED_LABELS** and **NO_ELIGIBLE_ORDERED_VARIABLE**. There are zero genuine human annotations. No exact breakpoint is inferred from the project name, score saturation, correlation, intended categories or a high cosine gap.

## Separate measurements

Observed exploratory disagreement remains D = |J - S|, where C is raw cosine and S = (C + 1)/2. Strict D > delta is used consistently. Delta = 0.20 and alpha = 0.30 remain provisional descriptive defaults; the threshold-sensitivity plot is not a validated error curve.

H is a genuinely independent, adjudicated human **overall answer-quality** assessment on [0,1], compatible with the judge's overall rubric. Humans also rate factual/logical correctness, relevance, completeness and grounding separately. Overall quality reflects these dimensions without invented arithmetic weights: the original judge rubric does not specify weights. H is not an intended category, reference similarity, automatic average of reviewers or LLM opinion. If a correctness-only human score is later analyzed, give it a separate name and do not silently substitute it for overall H.

Only when genuine independent review and reference validation exist may overall judge error E = |J - H| be evaluated. Missing, conflicted or unresolved H remains unavailable, never zero. E and D measure different things.

## Required evidence before confirmatory evaluation

1. Two different human reviewers independently assess narrative/question/reference/answer with judge/model identities, scores, cosine and intended category hidden. They supply their own identities, timestamps, dimension/overall scores, confidence and narrative evidence. The coordinator freezes both submissions before comparison. A documented third-person adjudication resolves discrepancies and reference conflicts. Equal scores alone do not establish correctness.
2. Bind every accepted annotation to the narrative/context/reference/answer hashes and a versioned review receipt. Independently validate references. Any reference correction creates a new dataset version; affected existing J/S measurements are quarantined or recomputed under separate authorization rather than overwritten.
3. Specify an ordered challenge variable with a defensible construct and independently reviewed levels. Domain and reasoning types remain nominal. Existing AI-proposed difficulty and deliberately altered categories are unvalidated and do not qualify. Validate ordering independently of the scores to be tested; do not sort levels by observed D or J.
4. Preregister cohort membership, independent case-family units, exclusions, deduplication rules, judge/profile/revision handling, primary error threshold and unacceptable error-rate threshold before seeing confirmatory outcomes. Keep all variants from the same family within one split. Cases already explored in TASK12/13 cannot be relabeled untouched confirmation data.
5. Design a prospective family-level precision/power study. Use at least 30 independently sampled families per ordered level as a planning floor, increasing it if the preregistered precision/power target requires more. This planning floor is not a power calculation or a claim that 30 is universally sufficient. One family with many answers does not supply many independent families. Missingness and shared text are reported explicitly.

## Proposed primary decision rule, to be locked before confirmation

Proposed human-error threshold epsilon = 0.20 and unacceptable error-rate threshold alpha = 0.30 are future protocol choices, not thresholds validated by current data. For each judge and ordered level, estimate the family-balanced proportion of reviewed answers with E > epsilon. Report numerator, denominator, family count, missing H/reference exclusions and 95% whole-family uncertainty intervals. Preserve within-family dependent variants; include duplicate-text sensitivity. For zero/all events, explain bootstrap degeneracy and provide a clearly labeled boundary-sensitive interval under its explicit sampling assumptions. Do not present a [0,0] bootstrap interval as proof of no risk.

A candidate breakpoint is the first preregistered level whose lower 95% error-rate interval exceeds alpha, with the next eligible higher level also exceeding alpha under the same rule. If family support or precision is inadequate, report insufficient data. This rule defines a level or interval on the validated grid, not an exact unobserved difficulty value. Report departures from monotonicity; do not force a monotone curve or move the crossing after inspection. Confirm with a separate held-out family sample under locked rules. Any change to this proposed rule must be documented before confirmatory labels/results are examined.

Sensitivity analysis varies epsilon over 0.10/0.20/0.30 and alpha over 0.20/0.30/0.40, and includes missing-label, reference-conflict, duplicate-text and family-weighting sensitivity. The single primary rule remains declared in advance; sensitivity cannot be used to select the most favorable crossing. Multiple judges/levels require a preregistered multiplicity or replication strategy.

## Explicit outcomes

- NOT_ESTABLISHED: no validated breakpoint conclusion.
- INSUFFICIENT_VALIDATED_LABELS: independent H/reference evidence missing or inadequate.
- NO_ELIGIBLE_ORDERED_VARIABLE: nominal or unreviewed challenge proposals only.
- INSUFFICIENT_INDEPENDENT_FAMILY_SUPPORT: prospective precision/support requirements unmet.
- NO_THRESHOLD_CROSSING: eligible data meet all prerequisites but the declared crossing rule is not observed. This is not equivalent to proof that a judge never fails.

Current TASK13 has only the first three status/reason outcomes above; no H-based threshold crossing has been evaluated. Appropriate uncertainty has one controlled draft, so no general uncertainty-sensitivity result can be validated. DAU campus access is still required for future Sheshnag verification and is unrelated to these human-validation prerequisites.
