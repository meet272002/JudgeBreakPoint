# Reasoning taxonomy

reasoning-v1: proposed rubric, ten categories. Question-cue rules only propose primary/secondary labels. No narrative-length inference or forced balance. Unknown stays unknown. Preserve proposed versus reviewed versus validated status; actual reviewed cases: 0. The generic legacy general_reasoning value remains readable for compatibility but cannot prove validation.

## direct_comprehension

**Definition:** Retrieve a fact explicitly stated in the narrative.

**Inclusion:** No unstated inference needed.

**Exclusion:** A necessary implicit step exists.

**Synthetic Example:** SYNTHETIC: The gate is blue. Question: What color is the gate?

**Boundary:** An explicit paraphrase remains comprehension.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## single_step_inference

**Definition:** Draw one supported unstated conclusion.

**Inclusion:** One warranted relation connects evidence and conclusion.

**Exclusion:** Several necessary steps or outside facts.

**Synthetic Example:** SYNTHETIC: Only ticket holders may enter; a visitor has no ticket. Can this visitor enter?

**Boundary:** Do not infer unstated rules.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## multi_step_inference

**Definition:** Combine two or more necessary supported inference steps.

**Inclusion:** Annotate each necessary link and source evidence.

**Exclusion:** Long text without multiple necessary steps.

**Synthetic Example:** SYNTHETIC: A key opens a box; the box contains the map; the map locates the exit. Explain the supported sequence.

**Boundary:** A list of explicit facts alone is not multi-step inference.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## causal_reasoning

**Definition:** Explain a supported cause or consequence.

**Inclusion:** Narrative supports a causal relation or explicit uncertainty.

**Exclusion:** Mere temporal order or outside causal knowledge.

**Synthetic Example:** SYNTHETIC: The pump stopped because its stated battery was empty. What caused the stop?

**Boundary:** An explicitly stated cause may make the question direct comprehension.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## constraint_satisfaction

**Definition:** Evaluate alternatives against stated requirements.

**Inclusion:** Identify requirements and test feasible alternatives.

**Exclusion:** Requirements are assumed or invented.

**Synthetic Example:** SYNTHETIC: A trip must cost at most 10 and finish by 5; options are (8,4) and (12,3). Which satisfies both?

**Boundary:** One explicit lookup can be easy despite constraint vocabulary.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## comparative_reasoning

**Definition:** Compare stated attributes of alternatives.

**Inclusion:** At least two alternatives and a relevant comparison.

**Exclusion:** A single entity or external product knowledge.

**Synthetic Example:** SYNTHETIC: A costs 5 and takes 2 hours; B costs 7 and takes 1. Which is cheaper?

**Boundary:** This can be simple direct comparison.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## trade_off_reasoning

**Definition:** Evaluate competing supported priorities.

**Inclusion:** Explain gains and sacrifices under explicit priorities.

**Exclusion:** Only one dominating option or invented preferences.

**Synthetic Example:** SYNTHETIC: A is cheaper; B is faster; both cost and time matter. Explain the trade-off without choosing unstated priorities.

**Boundary:** Do not invent a uniquely best answer.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## contradiction_detection

**Definition:** Identify incompatible supported statements.

**Inclusion:** Cite the conflicting claims and relevant scope.

**Exclusion:** Different preferences or nonoverlapping contexts.

**Synthetic Example:** SYNTHETIC: The same door is described as locked and unlocked at the same instant. Identify the conflict.

**Boundary:** Changes across time need not contradict.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## evidence_synthesis

**Definition:** Integrate multiple relevant evidence statements.

**Inclusion:** Explain what each stated fact contributes.

**Exclusion:** Redundant restatement or unsupported aggregation.

**Synthetic Example:** SYNTHETIC: Two witnesses report rain and wet ground; summarize the shared and distinct evidence without adding a cause.

**Boundary:** Synthesis can overlap multi-step inference but need not infer a new fact.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

## uncertainty_ambiguity

**Definition:** Reason about limits of evidence or multiple supported possibilities.

**Inclusion:** Identify missing facts and warranted uncertainty.

**Exclusion:** Unanswerable question presented as solvable or fabricated certainty.

**Synthetic Example:** SYNTHETIC: A parcel may arrive today or tomorrow; no tracking is available. What can be concluded about its exact arrival?

**Boundary:** Acknowledging uncertainty can be easy; level 5 is not automatically harder than every other question.

**Annotation Guidance:** Label the narrative-question pair; cite necessary evidence and steps; use unknown if unsupported.

Reviewers label the minimal necessary reasoning operation; record secondary operations only if needed. Cite evidence, separate supported inference from assumptions, and reconcile boundaries independently. Taxonomy categories are nominal; any ordering for breakpoint analysis requires a separate explicit justified review decision.
