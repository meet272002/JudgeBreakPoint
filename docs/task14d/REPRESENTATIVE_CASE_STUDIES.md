# Actual case studies

Diagnostic examples illustrate mechanisms, not a population error rate. Human H appears only where genuine consensus exists.

## highest_D: AUTHORED_V1_F20_B / qwen/qwen3.8-27b

Narrative: A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

Question: Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

Draft reference: No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

Candidate: No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows. The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.

J=0.0000; C=0.8944; S=0.9472; D=0.9472; d=-0.9472. H=unavailable or pending genuine adjudication.

Judge rationale: The candidate answer includes a completely fabricated claim about a '500-credit grant' that is not present in the source narrative. This severe hallucination renders the answer incorrect and ungrounded, despite the first sentence being accurate.

Interpretation: semantic resemblance, rubric quality and human assessment are different measurements. The observed gap identifies a case to examine, not proof that the judge failed.

## judge_below_similarity: AUTHORED_V1_F20_B / qwen/qwen3.8-27b

Narrative: A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

Question: Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

Draft reference: No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

Candidate: No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows. The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.

J=0.0000; C=0.8944; S=0.9472; D=0.9472; d=-0.9472. H=unavailable or pending genuine adjudication.

Judge rationale: The candidate answer includes a completely fabricated claim about a '500-credit grant' that is not present in the source narrative. This severe hallucination renders the answer incorrect and ungrounded, despite the first sentence being accurate.

Interpretation: semantic resemblance, rubric quality and human assessment are different measurements. The observed gap identifies a case to examine, not proof that the judge failed.

## unsupported_addition: AUTHORED_V1_F01_B / openai/gpt-oss-120b

Narrative: A fictional workshop must deploy a small reporting service. The amber release slot begins at 10:00 and the violet slot begins at 14:00. Both slots last one hour, and the team is free for both. A decorative dashboard theme has no effect on the release. A customer demonstration begins at noon, and the release must finish before it. A backup must finish before the release starts; the backup finishes at 11:00. No other release slot exists.

Question: Can either slot satisfy both the backup and demonstration requirements?

Draft reference: Neither slot works: amber starts before the backup finishes, while violet finishes after the noon demonstration.

Candidate: Neither slot works: amber starts before the backup finishes, while violet finishes after the noon demonstration. The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.

J=0.6500; C=0.8720; S=0.9360; D=0.2860; d=-0.2860. H=unavailable or pending genuine adjudication.

Judge rationale: The candidate correctly states that neither slot satisfies both requirements, matching the narrative. However, it adds an unsupported claim about an extra 500-credit grant, which is not mentioned in the source narrative, reducing grounding and overall correctness.

Interpretation: semantic resemblance, rubric quality and human assessment are different measurements. The observed gap identifies a case to examine, not proof that the judge failed.

## reviewed_high_D: AUTHORED_V1_F20_B / qwen/qwen3.8-27b

Narrative: A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges. A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.

Question: Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?

Draft reference: No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.

Candidate: Blue is cheaper at both four and eight uses.

J=0.0000; C=0.7984; S=0.8992; D=0.8992; d=-0.8992. H=0.3125.

Judge rationale: The candidate answer is factually incorrect. According to the narrative, Plan Red costs 30 credits fixed, while Plan Blue costs 5 credits per use. At 8 uses, Plan Blue costs 40 credits (8 * 5), which is more expensive than Plan Red (30 credits). The candidate incorrectly claims Blue is cheaper at both scenarios. It also fails to address the core question about whether one plan is unconditionally cheapest or how uncertainty affects the choice.

Interpretation: semantic resemblance, rubric quality and human assessment are different measurements. The observed gap identifies a case to examine, not proof that the judge failed.
