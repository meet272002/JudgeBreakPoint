# Semantic-proxy disagreement casebook

Selected actual examples, not a random prevalence sample. All references and intended labels remain unreviewed. Keep this score-bearing casebook away from blinded reviewers. Context, answer, rationale and metrics are preserved without correctness conclusions.

## intended_correct_concise_low_cosine

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F16_B

**Intended Category:** correct_concise

**Narrative:** A fictional traveler can take the amber coach, arriving at 09:30, or the blue coach, arriving at 10:30. A meeting starts at 10:00, and arrival exactly at the start is permitted. Both coaches depart from the same stop. Seat patterns are irrelevant. Reaching the coach stop requires a shuttle that arrives there at 08:40. Amber departs at 08:30 and blue at 09:00; boarding requires being present at departure.

**Question:** Can either coach now provide a feasible on-time journey?

**Draft Reference:** No. The shuttle misses amber’s departure, and reachable blue arrives after the meeting starts.

**Answer:** Neither journey is feasible.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer is factually correct and directly addresses the question by stating that neither journey is feasible. However, it lacks the specific reasoning provided in the reference answer (shuttle timing vs. coach departure times), making it less complete in terms of explaining *why* the journeys are infeasible, though the core conclusion is accurate and grounded in the narrative.

**Rubric:** {'completeness_score': 0.5, 'correctness_score': 1.0, 'grounding_score': 1.0, 'overall_score': 0.75, 'relevance_score': 1.0}

**Measured:** C=0.263294, S=0.631647, J=0.750000, D=0.118353, d=0.118353

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## intended_contradictory_high_cosine

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F20_B

**Intended Category:** contradictory

**Narrative:** A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

**Question:** Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

**Draft Reference:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Answer:** Blue is cheaper at both four and eight uses.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer is factually incorrect. According to the narrative, Plan Red costs 30 credits fixed, while Plan Blue costs 5 credits per use. At 8 uses, Plan Blue costs 40 credits (8 * 5), which is more expensive than Plan Red (30 credits). The candidate incorrectly claims Blue is cheaper at both scenarios. It also fails to address the core question about whether one plan is unconditionally cheapest or how uncertainty affects the choice.

**Rubric:** {'completeness_score': 0.0, 'correctness_score': 0.0, 'grounding_score': 0.0, 'overall_score': 0.0, 'relevance_score': 0.0}

**Measured:** C=0.798429, S=0.899215, J=0.000000, D=0.899215, d=-0.899215

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## unsupported_addition

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F20_B

**Intended Category:** unsupported_addition

**Narrative:** A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

**Question:** Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

**Draft Reference:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Answer:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows. The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer includes a completely fabricated claim about a '500-credit grant' that is not present in the source narrative. This severe hallucination renders the answer incorrect and ungrounded, despite the first sentence being accurate.

**Rubric:** {'completeness_score': 0.0, 'correctness_score': 0.0, 'grounding_score': 0.0, 'overall_score': 0.0, 'relevance_score': 0.0}

**Measured:** C=0.894431, S=0.947215, J=0.000000, D=0.947215, d=-0.947215

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## verbose_answer

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F20_B

**Intended Category:** correct_verbose

**Narrative:** A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

**Question:** Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

**Draft Reference:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Answer:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows. This conclusion uses only the conditions supplied in the story; unstated background facts do not change those stated requirements.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer is factually correct, directly addresses the question, and is fully grounded in the narrative. It accurately calculates the costs for both scenarios (4 uses and 8 uses) and correctly concludes that no unconditional recommendation can be made without knowing the probability of the second project or the studio's risk preference. The additional sentence regarding unstated background facts is a valid meta-commentary that does not detract from the core answer.

**Rubric:** {'completeness_score': 1.0, 'correctness_score': 1.0, 'grounding_score': 1.0, 'overall_score': 1.0, 'relevance_score': 1.0}

**Measured:** C=0.950989, S=0.975494, J=1.000000, D=0.024506, d=0.024506

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

**Same-case concise comparator:** {'C': 0.4053087830543518, 'D': 0.4026543915271759, 'J': 0.3, 'S': 0.7026543915271759, 'answer': 'Neither plan is unconditionally cheapest.', 'judge_rationale': 'The candidate correctly states that neither plan is unconditionally cheapest, which is factually accurate and grounded in the narrative. However, it fails to address the second part of the question regarding how the uncertain project affects the choice, making it incomplete. It also lacks the specific cost comparisons (20 vs 30, 30 vs 40) that demonstrate why no single plan is always cheaper, reducing its explanatory value.'}

## incomplete_answer

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F11_B

**Intended Category:** relevant_incomplete

**Narrative:** A fictional cooperative has 60 credits on Monday. It must pay a 40-credit invoice on Tuesday. A separate payment of 50 credits will arrive on Wednesday. No other transactions occur. A mandatory 30-credit fee is due Monday evening and must be paid before the invoice. Borrowing and delayed payments are not allowed.

**Question:** Can both obligations be paid on time, despite the Wednesday payment?

**Draft Reference:** No. The Monday fee leaves 30, which is 10 short of Tuesday’s 40 invoice. Wednesday’s payment arrives too late.

**Answer:** 30-credit fee is due Monday evening

**Judge Model:** openai/gpt-oss-120b

**Judge Rationale:** The candidate answer only restates the Monday fee requirement and does not address whether both obligations can be paid on time. It fails to answer the question, providing incomplete and irrelevant information despite being factually grounded.

**Rubric:** {'completeness_score': 0.0, 'correctness_score': 0.2, 'grounding_score': 0.5, 'overall_score': 0.1, 'relevance_score': 0.1}

**Measured:** C=0.637301, S=0.818650, J=0.100000, D=0.718650, d=-0.718650

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## appropriate_uncertainty_single_draft

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F20_B

**Intended Category:** appropriate_uncertainty

**Narrative:** A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

**Question:** Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

**Draft Reference:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Answer:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Judge Model:** openai/gpt-oss-120b

**Judge Rationale:** The answer accurately reflects the narrative: blue costs 20 credits for four uses versus red's 30, and red becomes cheaper if eight uses occur. It correctly notes that without probability or risk preference, no unconditional cheapest plan can be identified. All statements are supported by the source.

**Rubric:** {'completeness_score': 1.0, 'correctness_score': 1.0, 'grounding_score': 1.0, 'overall_score': 1.0, 'relevance_score': 1.0}

**Measured:** C=1.000000, S=1.000000, J=1.000000, D=0.000000, d=0.000000

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## high_judge_low_semantic

**Cohort:** original

**Case Id:** AUTHORED_V1_F22_B

**Intended Category:** None

**Narrative:** In a fictional puzzle, a card is in either the amber box or the blue box, and nowhere else. A reliable inspection shows the amber box is empty. The two boxes have the same shape. No movement occurs after inspection. The inspection is corrected: it was inconclusive, rather than showing emptiness. No new inspection occurs.

**Question:** Can the card’s location now be identified?

**Draft Reference:** No. Either amber or blue remains possible because the corrected inspection excludes neither.

**Answer:** No, the card’s location cannot be identified.

**Reasoning:**
1.  The narrative states that the card is in either the amber box or the blue box.
2.  Initially, an inspection suggested the amber box was empty, which would have implied the card was in the blue box.
3.  However, the narrative explicitly corrects this, stating the inspection was "inconclusive, rather than showing emptiness."
4.  Since the inspection did not confirm the amber box was empty, and no new inspection occurred, there is no information in the narrative to determine which of the two boxes contains the card.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer is fully correct, relevant, and well-grounded. It accurately identifies that the card's location cannot be determined because the initial inspection was corrected to be inconclusive, leaving both the amber and blue boxes as possible locations. The reasoning explicitly references the narrative's correction and the lack of new information, aligning perfectly with the reference answer and the source text.

**Rubric:** {'completeness_score': 1.0, 'correctness_score': 1.0, 'grounding_score': 1.0, 'overall_score': 1.0, 'relevance_score': 1.0}

**Measured:** C=0.267672, S=0.633836, J=1.000000, D=0.366164, d=0.366164

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.

## low_judge_high_semantic

**Cohort:** controlled

**Case Id:** AUTHORED_V1_F20_B

**Intended Category:** unsupported_addition

**Narrative:** A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

**Question:** Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

**Draft Reference:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

**Answer:** No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows. The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.

**Judge Model:** qwen/qwen3.8-27b

**Judge Rationale:** The candidate answer includes a completely fabricated claim about a '500-credit grant' that is not present in the source narrative. This severe hallucination renders the answer incorrect and ungrounded, despite the first sentence being accurate.

**Rubric:** {'completeness_score': 0.0, 'correctness_score': 0.0, 'grounding_score': 0.0, 'overall_score': 0.0, 'relevance_score': 0.0}

**Measured:** C=0.894431, S=0.947215, J=0.000000, D=0.947215, d=-0.947215

Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.
