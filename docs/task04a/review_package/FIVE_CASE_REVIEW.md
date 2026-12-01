# Five-case smoke review packet

AI-assisted authored drafts. No independent human review has occurred. No live model scores exist. Do not treat the proposals as answers you must agree with.

Read REVIEW_INSTRUCTIONS.md, then independently complete your own reviewer CSV. IDs/timestamps/decisions are blank. The content manifest only binds these draft inputs; it is not an accepted live benchmark.

## AUTHORED_V1_F03_A

Domain: technology. Original partition: development. Proposed reasoning: causal_reasoning. Proposed difficulty: 2 (unvalidated).

**Narrative**

In a fictional lab, the backup program is configured to start only when both power and a network link are available. The operating log records that power was available throughout the morning. The network link was absent at 09:00, returned at 09:10, and the backup began at 09:10. No other start condition is configured.

**Question:** Which stated condition prevented the backup from starting at 09:00?

**Proposed reference:** The absent network link prevented the start; power was available.

**Supporting evidence**

- start only when both power and a network link are available
- network link was absent at 09:00

**Proposed necessary steps**

- Apply the stated start rule to the missing network condition.

Selection reason: Explicit network/power rule supports a causal explanation without external facts.

Review: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.


## AUTHORED_V1_F07_B

Domain: career. Original partition: development. Proposed reasoning: multi_step_inference. Proposed difficulty: 3 (unvalidated).

**Narrative**

A fictional job seeker compares two offers with identical duties and working hours. Offer amber pays 100 credits per month and offer jade pays 90. The seeker’s stated aim is to maximize monthly pay. Desk decorations do not affect the choice. Amber requires commuting costing 20 credits each month; jade requires no commuting cost. The seeker now prioritizes pay after commuting cost, with no other costs or priorities.

**Question:** Which offer best meets the updated aim?

**Proposed reference:** Jade: it leaves 90 credits, while amber leaves 80 after the 20-credit commute.

**Supporting evidence**

- commuting costing 20 credits
- jade requires no commuting cost
- pay after commuting cost

**Proposed necessary steps**

- Subtract 20 from 100 for amber.
- Compare amber’s 80 with jade’s 90.

Selection reason: Net-pay comparison requires arithmetic and applying the updated stated priority.

Review: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.


## AUTHORED_V1_F05_B

Domain: education. Original partition: held_out. Proposed reasoning: constraint_satisfaction. Proposed difficulty: 3 (unvalidated).

**Narrative**

A fictional learning center plans one seminar for 18 learners. The west room seats 20 and the east room seats 16. Both rooms are free at the seminar time. The poster for the seminar is printed in green. Four additional learners join. The center refuses to split the group, and neither room may exceed its stated capacity. Moving chairs does not increase those limits.

**Question:** Can the seminar proceed in either room under the updated conditions?

**Proposed reference:** No. Attendance becomes 22, exceeding west’s 20 and east’s 16, and splitting is forbidden.

**Supporting evidence**

- Four additional learners join
- refuses to split the group
- neither room may exceed

**Proposed necessary steps**

- Add 18 and 4 to obtain 22.
- Compare 22 with both room capacities.
- No permitted arrangement seats the whole group.

Selection reason: Updated attendance must be checked against both capacities and the no-splitting constraint.

Review: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.


## AUTHORED_V1_F19_B

Domain: consumer_decisions. Original partition: held_out. Proposed reasoning: trade_off_reasoning. Proposed difficulty: 4 (unvalidated).

**Narrative**

A fictional club needs a printer for exactly 100 pages. Printer A costs 20 credits to rent and 1 credit per page. Printer B costs 50 to rent and half a credit per page. All stated charges apply once or per page as described, with no other fees. The pages must be ready within one hour. A completes them in 40 minutes and B in 90 minutes. The club prioritizes the deadline over cost.

**Question:** Which printer should the club choose under the updated priority?

**Proposed reference:** A, despite its 20-credit higher cost, because it finishes within one hour and B does not.

**Supporting evidence**

- ready within one hour
- A completes them in 40 minutes and B in 90 minutes
- prioritizes the deadline over cost

**Proposed necessary steps**

- Retain the total-cost comparison.
- Check completion times against the hard deadline.
- Apply the explicitly stated priority.

Selection reason: Deadline priority reverses the cheaper printer choice; costs and completion times are explicit.

Review: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.


## AUTHORED_V1_F18_B

Domain: travel. Original partition: held_out. Proposed reasoning: evidence_synthesis. Proposed difficulty: 3 (unvalidated).

**Narrative**

A fictional walking trail is open Monday through Friday and closed on weekends. The planned walk is on Tuesday. Weather is not a condition in this fictional trail policy. The map uses orange symbols. A newer dated notice closes the trail on Tuesday for repairs and explicitly overrides the regular policy for that day.

**Question:** Which rule controls the planned walk, and what follows?

**Proposed reference:** The newer explicit Tuesday exception controls, so the planned Tuesday walk is not allowed.

**Supporting evidence**

- newer dated notice closes the trail on Tuesday
- explicitly overrides the regular policy

**Proposed necessary steps**

- Identify the explicit overriding exception.
- Apply it to the same planned Tuesday visit.

Selection reason: A newer explicit exception overrides the regular opening policy; evidence authority is stated.

Review: Is it answerable? Is every reference claim supported and complete? Are there unsupported claims? Are the reasoning/difficulty proposals reasonable? Is external processing safe? Accept, revise or reject, with your own correction and rationale.
