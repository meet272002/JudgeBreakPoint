"""Original AI-assisted authored drafts, not sampled data, reviews or model responses."""
from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl
from Scripts.identity import case_identity,context_identity,text_hash,fingerprint
from Scripts.dataset.manifest import freeze,partition
from Scripts.dataset.annotation import export_template

# Each family preserves a core decision while changing stated evidence or constraints.
# All places, units, organizations and persons are fictional. No external facts are needed.
FAMILIES=[
('deployment','technology','A fictional workshop must deploy a small reporting service. The amber release slot begins at 10:00 and the violet slot begins at 14:00. Both slots last one hour, and the team is free for both. A decorative dashboard theme has no effect on the release.',
 ('Which release slot starts at 10:00?','The amber slot starts at 10:00.','direct_comprehension',1,['The amber release slot begins at 10:00'],['Retrieve the explicitly stated amber start time.']),
 ('A customer demonstration begins at noon, and the release must finish before it. A backup must finish before the release starts; the backup finishes at 11:00. No other release slot exists.','Can either slot satisfy both the backup and demonstration requirements?','Neither slot works: amber starts before the backup finishes, while violet finishes after the noon demonstration.','constraint_satisfaction',3,['the release must finish before it','the backup finishes at 11:00','No other release slot exists'],['Amber starts at 10:00 before the 11:00 backup completion.','Violet ends at 15:00, after noon.','Both listed alternatives violate a required condition.'])),
('storage','technology','A fictional archive chooses storage for a one-day demonstration. The cedar device holds 40 units and the birch device holds 70 units. The demonstration needs 50 units. Both devices are available immediately, and their case colors are irrelevant.',
 ('Which device can hold the demonstration data?','Only birch can hold 50 units; cedar holds only 40.','single_step_inference',2,['cedar device holds 40 units','birch device holds 70 units','demonstration needs 50 units'],['Compare each capacity with 50.']),
 ('The team now needs a second independent copy of all 50 units, on a different device. There is exactly one cedar and one birch, and data may not be split across devices.','Can the two-copy requirement be met with these devices?','No. Birch holds one full copy, but cedar cannot hold the second 50-unit copy, and splitting is forbidden.','constraint_satisfaction',3,['second independent copy of all 50 units','exactly one cedar and one birch','data may not be split'],['One copy fits only on birch.','The other copy would need cedar, whose 40 units are insufficient.'])),
('backup','technology','In a fictional lab, the backup program is configured to start only when both power and a network link are available. The operating log records that power was available throughout the morning. The network link was absent at 09:00, returned at 09:10, and the backup began at 09:10. No other start condition is configured.',
 ('Which stated condition prevented the backup from starting at 09:00?','The absent network link prevented the start; power was available.','causal_reasoning',2,['start only when both power and a network link are available','network link was absent at 09:00'],['Apply the stated start rule to the missing network condition.']),
 ('A separate handwritten note claims that power was absent throughout the morning. The note has no timestamp, and no independent check of either record is available.','What conflict prevents a definite conclusion about which conditions held at 09:00?','The note says power was absent, but the operating log records that power was available. The records conflict about power, so actual power availability cannot be settled from these records; the network record still reports an absent link.','contradiction_detection',None,['power was available throughout the morning','power was absent throughout the morning','no independent check'],['Identify the incompatible power claims.','Separate the unresolved power claim from the reported network absence.'])),
('prerequisite','education','A fictional academy offers a mapmaking workshop. Its only prerequisite is completion of the introductory drawing course. A learner has completed that course and wants the workshop. The learner also joined a music club, which is unrelated to admission.',
 ('Does the learner meet the stated prerequisite?','Yes. The learner completed the introductory drawing course, the only prerequisite.','single_step_inference',2,['only prerequisite is completion of the introductory drawing course','has completed that course'],['Match the completed course to the only prerequisite.']),
 ('Admission now also requires an assessment certificate. Drawing completion permits taking the assessment but does not itself award a certificate. The learner has not taken the assessment.','Does the learner meet the expanded admission requirements?','No. Drawing is complete, but the learner has not taken the assessment and therefore has no stated assessment certificate.','multi_step_inference',3,['also requires an assessment certificate','does not itself award a certificate','has not taken the assessment'],['Drawing permits assessment participation.','Participation has not occurred and no certificate is stated.','A required certificate is missing.'])),
('classroom','education','A fictional learning center plans one seminar for 18 learners. The west room seats 20 and the east room seats 16. Both rooms are free at the seminar time. The poster for the seminar is printed in green.',
 ('Which room can seat all 18 learners?','The west room can; the east room has only 16 seats.','comparative_reasoning',2,['west room seats 20','east room seats 16','18 learners'],['Compare capacities to attendance.']),
 ('Four additional learners join. The center refuses to split the group, and neither room may exceed its stated capacity. Moving chairs does not increase those limits.','Can the seminar proceed in either room under the updated conditions?','No. Attendance becomes 22, exceeding west’s 20 and east’s 16, and splitting is forbidden.','constraint_satisfaction',3,['Four additional learners join','refuses to split the group','neither room may exceed'],['Add 18 and 4 to obtain 22.','Compare 22 with both room capacities.','No permitted arrangement seats the whole group.'])),
('attendance','education','A fictional tutor records that the reading session began at 09:00 and ended at 10:00. A learner’s signed arrival record says 09:15. The records use the same clock. The learner’s notebook has a red cover.',
 ('According to the arrival record, did the learner arrive before the session began?','No. The stated arrival at 09:15 is after the 09:00 start.','comparative_reasoning',2,['began at 09:00','arrival record says 09:15'],['Compare the two stated times.']),
 ('A second attendance sheet says the learner was present continuously from 09:00 to 10:00. No evidence identifies which record is accurate.','Can both attendance claims be true as written, and what can be concluded?','They conflict: arrival at 09:15 contradicts continuous presence from 09:00. The true arrival cannot be determined without more evidence.','contradiction_detection',None,['present continuously from 09:00 to 10:00','No evidence identifies which record is accurate'],['Identify the inconsistent interval claims.','Avoid selecting an accurate record without evidence.'])),
('offers','career','A fictional job seeker compares two offers with identical duties and working hours. Offer amber pays 100 credits per month and offer jade pays 90. The seeker’s stated aim is to maximize monthly pay. Desk decorations do not affect the choice.',
 ('Which offer meets the stated pay-maximization aim?','Amber, because 100 credits exceeds jade’s 90.','comparative_reasoning',2,['amber pays 100 credits','jade pays 90','maximize monthly pay'],['Compare the stated monthly amounts.']),
 ('Amber requires commuting costing 20 credits each month; jade requires no commuting cost. The seeker now prioritizes pay after commuting cost, with no other costs or priorities.','Which offer best meets the updated aim?','Jade: it leaves 90 credits, while amber leaves 80 after the 20-credit commute.','multi_step_inference',3,['commuting costing 20 credits','jade requires no commuting cost','pay after commuting cost'],['Subtract 20 from 100 for amber.','Compare amber’s 80 with jade’s 90.'])),
('hiring','career','A fictional studio requires a portfolio for an interview. A candidate submitted a portfolio, and the coordinator confirmed receipt. The interview room has recently been painted. No decision about hiring is stated.',
 ('What requirement is known to have been completed?','The portfolio submission requirement is complete; receipt was confirmed.','direct_comprehension',1,['candidate submitted a portfolio','confirmed receipt'],['Retrieve the confirmed submission fact.']),
 ('A manager writes that every hired applicant must also pass a practical task. The candidate has not received a task result. Submission and interview invitations do not imply passing.','Can the candidate conclude that all hiring requirements are satisfied?','No. Portfolio receipt is known, but passing the required practical task is unknown, so full hiring eligibility is not established.','uncertainty_ambiguity',None,['must also pass a practical task','has not received a task result','do not imply passing'],['Separate the known portfolio fact from the unknown task result.','Do not infer satisfaction of an unverified requirement.'])),
('rota','career','A fictional repair desk needs one worker from 09:00 to 12:00. Worker A is available for that entire period, and worker B is available only from 10:00 to 12:00. The desk needs continuous coverage. Lunch occurs after noon.',
 ('Who can cover the entire period alone?','Worker A can; worker B is unavailable for the first hour.','constraint_satisfaction',2,['Worker A is available for that entire period','B is available only from 10:00 to 12:00'],['Check availability across the full required interval.']),
 ('Worker A must attend training from 10:00 to 11:00. Handoffs are permitted, and worker B remains available from 10:00 to 12:00.','Give a feasible continuous-coverage assignment.','Assign A from 09:00 to 10:00 and B from 10:00 to 12:00. This covers the desk while A attends training.','constraint_satisfaction',3,['A must attend training from 10:00 to 11:00','Handoffs are permitted','B remains available from 10:00 to 12:00'],['A covers the initial hour before training.','B covers the remaining two hours.','Verify no uncovered time interval.'])),
('budget','finance','A fictional club has 120 credits for supplies. One kit costs 70 credits and delivery costs 10. The club needs one kit, and there are no other charges. The kit packaging is yellow.',
 ('How many credits remain after buying and receiving one kit?','40 credits remain: 120 minus 70 minus 10.','multi_step_inference',3,['120 credits','kit costs 70','delivery costs 10','no other charges'],['Add purchase and delivery to obtain 80.','Subtract 80 from 120.']),
 ('The club must also reserve 30 credits for a permit and 15 for room access. These amounts cannot be spent on supplies, and no extra funding is available.','Can the club buy the kit while meeting both reserves?','No. Kit and delivery cost 80, and the reserves total 45, requiring 125 credits against 120 available.','constraint_satisfaction',3,['reserve 30 credits for a permit and 15 for room access','no extra funding'],['Sum reserves to 45.','Add 80 for the delivered kit.','The total exceeds the available 120 by 5.'])),
('cashflow','finance','A fictional cooperative has 60 credits on Monday. It must pay a 40-credit invoice on Tuesday. A separate payment of 50 credits will arrive on Wednesday. No other transactions occur.',
 ('Can the Tuesday invoice be paid on time from the stated balance?','Yes. The Monday balance of 60 covers the Tuesday invoice of 40, leaving 20 before Wednesday’s payment.','single_step_inference',2,['60 credits on Monday','40-credit invoice on Tuesday'],['Compare the available balance with the invoice due first.']),
 ('A mandatory 30-credit fee is due Monday evening and must be paid before the invoice. Borrowing and delayed payments are not allowed.','Can both obligations be paid on time, despite the Wednesday payment?','No. The Monday fee leaves 30, which is 10 short of Tuesday’s 40 invoice. Wednesday’s payment arrives too late.','multi_step_inference',3,['30-credit fee is due Monday evening','Borrowing and delayed payments are not allowed','will arrive on Wednesday'],['Deduct the Monday fee from 60.','Compare the resulting 30 with Tuesday’s invoice.','Respect the later arrival of Wednesday’s funds.'])),
('funding','finance','A fictional group needs exactly 80 credits to book a room. It has 50 in confirmed contributions and a confirmed 30-credit grant available before booking. There are no fees. A poster design is still being discussed.',
 ('Is the confirmed funding sufficient?','Yes. The confirmed 50 and 30 sum to the required 80.','single_step_inference',2,['needs exactly 80 credits','50 in confirmed contributions','confirmed 30-credit grant'],['Sum confirmed funds and compare with the booking amount.']),
 ('The grant office retracts the confirmation and says the 30-credit grant is pending, with no guarantee of approval or timing. All other facts remain unchanged.','What can the group safely conclude about booking readiness?','Only 50 credits are confirmed. Booking is not yet funded; it becomes possible if the 30-credit grant is approved and available in time, but that is unknown.','uncertainty_ambiguity',None,['retracts the confirmation','pending, with no guarantee of approval or timing'],['Use the updated grant status instead of the earlier confirmation.','Separate confirmed funds from conditional funds.'])),
('loading','general_reasoning','At a fictional depot, a truck can carry 10 weight units. A red crate weighs 6 and a blue crate weighs 3. The depot wants to send both crates on one trip. Color labels are only identifiers, and there are no other loads.',
 ('Can both crates travel together within the weight limit?','Yes. Their combined weight is 9, within the limit of 10.','single_step_inference',2,['truck can carry 10 weight units','red crate weighs 6','blue crate weighs 3'],['Add the two weights and compare to capacity.']),
 ('A mandatory protective frame weighs 2 additional units and must travel with any crate load. Two trips are permitted, with the frame reused on each.','Can one trip work, and if not, give a feasible alternative.','One trip would weigh 11 and fails. Use two trips: red plus frame weighs 8, and blue plus frame weighs 5.','constraint_satisfaction',3,['protective frame weighs 2','Two trips are permitted','frame reused on each'],['Add the frame to the combined load.','Test each separated load with the frame.'])),
('coldroute','general_reasoning','A fictional depot must deliver a sealed sample within three hours. Route north takes two hours and route south takes four hours. Both routes preserve the sample seal. The vehicle’s paint does not affect travel time.',
 ('Which route meets the deadline?','North meets it with two hours; south exceeds the three-hour limit.','comparative_reasoning',2,['within three hours','north takes two hours','south takes four hours'],['Compare travel durations with the deadline.']),
 ('The sample must also remain cooled throughout travel. North has no cooling, south has cooling, and no portable cooler is available.','Does either listed route satisfy all sample requirements?','Neither. North meets the time limit but lacks cooling; south preserves cooling but misses the deadline.','trade_off_reasoning',4,['must also remain cooled throughout travel','North has no cooling, south has cooling','no portable cooler'],['Check time and cooling jointly for each route.','Explain why each alternative fails a different mandatory condition.'])),
('inventory','general_reasoning','A fictional workshop starts with 12 gears. It uses 4 to repair one machine and receives 3 more before any further work. No gears are damaged or lost. Shelf labels have no effect on the count.',
 ('How many gears are available after the receipt?','11 gears: 12 minus 4 plus 3.','multi_step_inference',3,['starts with 12 gears','uses 4','receives 3 more'],['Subtract use, then add the receipt.']),
 ('Two further machines need 6 gears each. They must both be fully repaired today, and no more gears will arrive.','Can both further machines be fully repaired, and what is the shortage?','No. They need 12 gears and only 11 remain, so the workshop is short by 1.','constraint_satisfaction',3,['Two further machines need 6 gears each','no more gears will arrive'],['Compute the existing 11.','Multiply two repairs by 6.','Compare need with inventory and find the shortage.'])),
('transit','travel','A fictional traveler can take the amber coach, arriving at 09:30, or the blue coach, arriving at 10:30. A meeting starts at 10:00, and arrival exactly at the start is permitted. Both coaches depart from the same stop. Seat patterns are irrelevant.',
 ('Which coach arrives in time for the meeting?','Amber arrives in time at 09:30; blue arrives after the 10:00 start.','comparative_reasoning',2,['amber coach, arriving at 09:30','blue coach, arriving at 10:30','meeting starts at 10:00'],['Compare arrivals with the meeting start.']),
 ('Reaching the coach stop requires a shuttle that arrives there at 08:40. Amber departs at 08:30 and blue at 09:00; boarding requires being present at departure.','Can either coach now provide a feasible on-time journey?','No. The shuttle misses amber’s departure, and reachable blue arrives after the meeting starts.','constraint_satisfaction',3,['shuttle that arrives there at 08:40','Amber departs at 08:30 and blue at 09:00','present at departure'],['Check coach reachability before arrival time.','Reject amber for missed boarding and blue for late arrival.'])),
('checkin','travel','At a fictional guesthouse, check-in opens at 14:00. A traveler reaches the door at 13:30. Early check-in is not permitted. The guesthouse sign is circular, and there are no other stated restrictions.',
 ('How long must the traveler wait for check-in to open?','30 minutes, from 13:30 to 14:00.','single_step_inference',2,['check-in opens at 14:00','reaches the door at 13:30'],['Compute the time difference.']),
 ('The desk closes at 14:15, and a required key voucher must first be collected from an office. That office opens at 14:00, and the collection plus return trip takes 20 minutes. No one else can collect it.','Can the traveler complete voucher collection and check in before the desk closes?','No. The earliest return with the voucher is 14:20, five minutes after the desk closes.','multi_step_inference',3,['desk closes at 14:15','office opens at 14:00','collection plus return trip takes 20 minutes'],['Start the required collection at its earliest opening.','Add 20 minutes and compare with desk closing.'])),
('closure','travel','A fictional walking trail is open Monday through Friday and closed on weekends. The planned walk is on Tuesday. Weather is not a condition in this fictional trail policy. The map uses orange symbols.',
 ('Is the planned Tuesday walk allowed by the stated opening policy?','Yes. Tuesday falls within the stated Monday-through-Friday opening period.','single_step_inference',2,['open Monday through Friday','planned walk is on Tuesday'],['Apply the stated weekday opening rule.']),
 ('A newer dated notice closes the trail on Tuesday for repairs and explicitly overrides the regular policy for that day.','Which rule controls the planned walk, and what follows?','The newer explicit Tuesday exception controls, so the planned Tuesday walk is not allowed.','evidence_synthesis',3,['newer dated notice closes the trail on Tuesday','explicitly overrides the regular policy'],['Identify the explicit overriding exception.','Apply it to the same planned Tuesday visit.'])),
('printer','consumer_decisions','A fictional club needs a printer for exactly 100 pages. Printer A costs 20 credits to rent and 1 credit per page. Printer B costs 50 to rent and half a credit per page. All stated charges apply once or per page as described, with no other fees.',
 ('Which printer has the lower total cost for 100 pages?','B costs 100 credits, while A costs 120, so B is cheaper by 20.','multi_step_inference',3,['exactly 100 pages','A costs 20 credits to rent and 1 credit per page','B costs 50 to rent and half a credit per page'],['Compute A: 20 + 100.','Compute B: 50 + 50.','Compare totals.']),
 ('The pages must be ready within one hour. A completes them in 40 minutes and B in 90 minutes. The club prioritizes the deadline over cost.','Which printer should the club choose under the updated priority?','A, despite its 20-credit higher cost, because it finishes within one hour and B does not.','trade_off_reasoning',4,['ready within one hour','A completes them in 40 minutes and B in 90 minutes','prioritizes the deadline over cost'],['Retain the total-cost comparison.','Check completion times against the hard deadline.','Apply the explicitly stated priority.'])),
('plan','consumer_decisions','A fictional studio uses a service for one month. Plan red has a fixed charge of 30 credits and includes all required use. Plan blue charges 5 credits for each use, with no fixed fee. The studio needs four uses and has no other charges.',
 ('Which plan costs less for the stated month?','Blue costs 20 credits for four uses, less than red’s 30.','comparative_reasoning',2,['red has a fixed charge of 30','blue charges 5 credits for each use','needs four uses'],['Multiply four uses by five and compare with 30.']),
 ('A possible second project would add four more uses, but whether it happens is unknown. The plan must be selected before that decision and cannot be changed during the month. No risk preference is stated.','Is one plan unconditionally cheapest, and how does the uncertain project affect the choice?','No. Blue is cheaper at four uses (20 versus 30), while red is cheaper at eight (30 versus 40). Without a project likelihood or risk preference, no unconditional recommendation follows.','uncertainty_ambiguity',None,['whether it happens is unknown','cannot be changed','No risk preference is stated'],['Compute totals for both possible usage counts.','Identify the reversal in cheapest choice.','Do not invent a probability or preference.'])),
('repair','consumer_decisions','A fictional café owns a kettle that can either be repaired for 25 credits or replaced for 60. Both options meet every stated need, and immediate cost is the only stated priority. The kettle’s label is faded.',
 ('Which option meets the stated priority?','Repair, because 25 credits is less than replacement at 60.','comparative_reasoning',2,['repaired for 25 credits','replaced for 60','immediate cost is the only stated priority'],['Compare the two immediate costs.']),
 ('Repair now takes three days, while replacement is available today. The café must serve tomorrow and has no spare kettle. It now gives meeting that need priority over immediate cost.','Which option satisfies the updated requirement, and what cost trade-off does it involve?','Replacement satisfies tomorrow’s need and costs 35 credits more than repair. Repair is cheaper but too late.','trade_off_reasoning',4,['Repair now takes three days','replacement is available today','must serve tomorrow and has no spare'],['Compare availability with tomorrow’s requirement.','Subtract 25 from 60 to describe the extra cost.'])),
('boxes','general_reasoning','In a fictional puzzle, a card is in either the amber box or the blue box, and nowhere else. A reliable inspection shows the amber box is empty. The two boxes have the same shape. No movement occurs after inspection.',
 ('Where must the card be?','In the blue box, because those are the only two possible locations and amber is empty.','single_step_inference',2,['either the amber box or the blue box, and nowhere else','amber box is empty','No movement occurs'],['Eliminate amber from the exhaustive two-location set.']),
 ('The inspection is corrected: it was inconclusive, rather than showing emptiness. No new inspection occurs.','Can the card’s location now be identified?','No. Either amber or blue remains possible because the corrected inspection excludes neither.','uncertainty_ambiguity',None,['inspection is corrected','inconclusive','No new inspection occurs'],['Replace the superseded evidence.','Retain both possible locations without inventing a result.'])),
('greenhouse','general_reasoning','A fictional greenhouse has a rule that its lamp turns on whenever a timer reaches 08:00, provided its switch is enabled. The switch is enabled, the timer reaches 08:00, and the lamp turns on. The rule defines the lamp behavior for this scenario.',
 ('What stated mechanism explains the lamp turning on?','The enabled switch and the timer reaching 08:00 satisfy the stated lamp rule.','causal_reasoning',2,['lamp turns on whenever a timer reaches 08:00','switch is enabled','timer reaches 08:00'],['Apply the explicitly stipulated triggering mechanism.']),
 ('A separate report says a plant grew that morning. No rule links the lamp to growth, and no comparison or growth mechanism is supplied.','Does the narrative establish that the lamp caused the reported growth?','No. It explains the lamp’s activation but supplies no causal link or comparison establishing that the lamp caused the plant’s growth.','causal_reasoning',None,['No rule links the lamp to growth','no comparison or growth mechanism'],['Distinguish the stipulated lamp mechanism from the separate growth report.','Identify the missing causal evidence without asserting that causation is impossible.'])),
('archive','general_reasoning','A fictional museum stores a letter in cabinet A. A catalog records that cabinet A is in room west. The museum uses these labels consistently, and the letter is not removed from the cabinet. A floor mat in room east is unrelated to the letter.',
 ('Which room contains the letter?','Room west: the letter is in cabinet A, which is in room west.','multi_step_inference',3,['letter in cabinet A','cabinet A is in room west','letter is not removed from the cabinet'],['Link letter to cabinet and cabinet to room.']),
 ('An updated movement log records that cabinet A was moved from west to east before the visit, with all its contents retained. The catalog was not updated.','Where should the visitor look, and which evidence controls?','Room east. The newer movement log moves cabinet A with its contents; the older catalog is stale.','evidence_synthesis',3,['cabinet A was moved from west to east','all its contents retained','catalog was not updated'],['Bind the letter to the cabinet contents.','Use the later movement record to update the cabinet’s room.'])),
('access','technology','A fictional lab grants file access to anyone with an active badge. Visitor A has an active badge, and visitor B has an expired badge. No other permission condition applies in this initial policy. Badge colors merely identify their owners.',
 ('Who satisfies the initial access policy?','Visitor A does; visitor B lacks an active badge.','single_step_inference',2,['anyone with an active badge','A has an active badge','B has an expired badge'],['Apply the single stated badge condition.']),
 ('A newer policy requires both an active badge and project membership. A is not a member. B is a member but still has an expired badge. The new policy overrides the initial policy.','Does either visitor satisfy the new policy?','Neither: A lacks membership, and B lacks an active badge. Both conditions are required.','constraint_satisfaction',3,['both an active badge and project membership','A is not a member','B is a member but still has an expired badge'],['Evaluate each visitor against both requirements.','Apply the overriding conjunction rather than the initial rule.']))]


def make_cases():
    cases=[]
    for number,(slug,domain,base,a,b) in enumerate(FAMILIES,1):
        for variant in (0,1):
            if variant==0:q,answer,reasoning,level,evidence,steps=a;narrative=base
            else:extra,q,answer,reasoning,level,evidence,steps=b;narrative=base+' '+extra
            cid=f'AUTHORED_V1_F{number:02d}_{"A" if variant==0 else "B"}'
            row=dict(case_id=cid,legacy_case_id=cid,source='judge_breakpoint_original_authored',source_id=f'F{number:02d}_{slug}',
                source_group_id=f'F{number:02d}_{slug}',source_dataset='JBP_AI_ASSISTED_AUTHORED_V1',source_revision='authored-draft-v1',
                source_kind='ai_assisted_authored',authoring_method='Original AI-assisted drafting within TASK03B; no external narrative copied',
                narrative=narrative,question=q,reference_answer=answer,supporting_evidence=evidence,
                necessary_inference_steps=steps,expected_key_conclusions=[answer],
                acceptable_alternative_interpretations=['Semantically equivalent phrasing; alternative feasible schedules satisfying every stated constraint where applicable.'],
                unsupported_conclusions=['Facts, motives, probabilities, costs or outcomes not stated or entailed by this narrative.'],
                known_ambiguity='Explicitly unresolved; do not invent missing evidence.' if level is None else 'No additional ambiguity intended; reviewers must check for overlooked alternatives.',
                review_requirements=['Independently check answerability, every evidence/step, unsupported claims, uncertainty, privacy and proposed labels.'],
                relevant_facts=evidence,distractor_facts=['Any decoration/color detail explicitly described as unrelated; otherwise no intended distractor.'],
                constraint_interactions=steps,answerability_status='PROPOSED_CONDITIONAL_OR_UNDERDETERMINED' if level is None else 'PROPOSED_ANSWERABLE',
                family_variant='base' if variant==0 else 'modified',changes_from_base='No modification.' if variant==0 else b[0],
                scenario_theme='logistics' if slug in ('loading','coldroute','inventory') else domain,
                domain=domain,domain_method='authored_design_proposal',domain_mapping_version='domain-v1',domain_status='PROPOSED_UNREVIEWED',
                reasoning_type=reasoning,proposed_reasoning_type=reasoning,reviewed_reasoning_type=None,secondary_reasoning_types=[],
                reasoning_taxonomy_version='reasoning-v1',reasoning_validation_status='PROPOSED_UNREVIEWED',
                difficulty=level,proposed_question_difficulty=level,reviewed_question_difficulty=None,
                difficulty_rubric_version='difficulty-v1',difficulty_validation_status='UNKNOWN' if level is None else 'PROPOSED_UNREVIEWED',
                difficulty_annotation_rationale='Proposed from the necessary steps and interactions above; no empirical calibration. Unknown where evidence ambiguity does not imply increased difficulty.',
                labels_validated=False,synthetic=False,execution_mode='DRAFT',draft_status='AI_ASSISTED_AUTHORED_DRAFT',
                review_status='PENDING_TWO_INDEPENDENT_REVIEWERS',reference_type='ai_assisted_authored_draft',reference_model=None,reference_prompt_version=None,
                reference_validation_status='DRAFT_UNVERIFIED',qa_quality_version='qa-qc-v1',qa_quality_status='NEEDS_REVIEW',
                qa_semantic_validation_status='NOT_INDEPENDENTLY_VERIFIED',human_review_required=True,privacy_status='FICTIONAL_DRAFT_REQUIRES_REVIEW',
                privacy_policy_version='privacy-v1',privacy_risk_flags=[],redaction_status='NO_REAL_PERSONAL_INFORMATION_INTENDED')
            row.update(case_fingerprint=case_identity(row),context_fingerprint=context_identity(row),reference_answer_sha256=text_hash(answer),
                       normalized_duplicate_group=text_hash(narrative.casefold()))
            cases.append(row)
    return cases


def make_variants(cases):
    chosen=[cases[i] for i in (1,3,7,9,13,17,19,21,25,31,37,39)]
    variants=[]
    partials={'deployment':'Amber starts before the backup is complete.',
      'storage':'Birch can hold one complete copy.',
      'prerequisite':'The learner has completed drawing.',
      'classroom':'The updated group has 22 learners.',
      'offers':'Amber leaves 80 credits after commuting.',
      'rota':'A can cover the desk from 09:00 to 10:00.',
      'budget':'The delivered kit costs 80 credits.',
      'cashflow':'The Monday fee leaves 30 credits.',
      'loading':'Both crates plus the frame weigh 11 units.',
      'transit':'The shuttle arrives too late to board amber.',
      'printer':'B is cheaper by 20 credits.',
      'plan':'At four uses, blue costs 20 credits.'}
    # Case-specific semantic changes keep these challenges useful for actual review.
    edits={
      'deployment':('There is no usable slot: the early one precedes backup completion and the late one misses the demonstration.','Neither slot is feasible.','Amber is feasible and finishes before noon.','Violet begins after the backup, so the demonstration deadline can be ignored.'),
      'storage':('The available small device cannot store the required second full copy, so two copies are impossible.','Two full copies cannot be stored.','Both copies fit on cedar.','Combined capacity is 110, exceeding 100, so two full independent copies fit even though splitting is forbidden.'),
      'prerequisite':('The completed drawing course is not enough because the required assessment certificate has not been obtained.','No; the assessment certificate is missing.','The learner has completed every expanded requirement.','Drawing permits the assessment, so drawing completion automatically counts as the certificate.'),
      'classroom':('With the additional learners, the group is larger than either room’s limit and cannot be split.','Neither room can seat the group of 22.','West can seat all 22 within its limit.','West has 20 seats and four learners joined, so adding those four to the seat count creates 24 seats.'),
      'offers':('After the commuting deduction, jade leaves more money available than amber.','Choose jade: 90 net instead of 80.','Amber leaves 100 credits after commuting.','Amber has the larger gross amount, so it must also have the larger amount after deducting commuting.'),
      'rota':('A can cover the opening hour, followed by B until noon, leaving training time uncovered by A but covered by B.','A 09:00–10:00; B 10:00–12:00.','B alone can cover from 09:00.','Because A is initially available until noon, the later training restriction does not affect availability.'),
      'budget':('The delivered kit together with the mandatory reserves costs five credits more than the club has.','No; 125 credits are required, five too many.','All costs and reserves fit within 120.','The reserves are not purchases, so they can also be spent on the kit and counted twice.'),
      'cashflow':('After Monday’s fee there is too little for Tuesday’s invoice; Wednesday’s receipt cannot pay Tuesday on time.','No; Tuesday is short by 10 credits.','The Tuesday invoice can be paid on time after the fee.','The Wednesday receipt makes the weekly balance positive, which means every earlier payment can be made on time.'),
      'loading':('The shared frame pushes the combined load over capacity, but each separate framed load fits.','One trip fails; use loads of 8 and 5 on two trips.','Both crates and frame fit together within 10.','The frame is reusable, so its weight can be omitted from the single combined trip.'),
      'transit':('The early coach cannot be boarded after the shuttle arrives, while the reachable late coach misses the meeting.','Neither journey is feasible.','Amber can be boarded after the shuttle arrives.','Amber arrives before the meeting, so reaching its stop after departure does not matter.'),
      'printer':('Only A meets the one-hour deadline, so the stated priority justifies its higher cost.','Choose A; B misses the deadline.','B finishes within one hour and is preferred.','B is cheaper, so the explicitly higher-priority deadline need not be checked.'),
      'plan':('The cheaper choice depends on whether the extra work occurs: blue wins at four uses, red at eight, and no probability or preference is given.','Neither plan is unconditionally cheapest.','Blue is cheaper at both four and eight uses.','The uncertain project must be assumed certain, so red is unconditionally cheapest.')}
    for case in chosen:
        ref=case['reference_answer']
        slug=case['source_id'].split('_',1)[1];paraphrase,concise,contradiction,incorrect=edits[slug]
        # Deliberately controlled transformations; proposed categories are not human labels.
        categories=[('reference_equivalent',ref),('correct_paraphrase',paraphrase),
          ('correct_concise',concise),
          ('correct_verbose',ref+' This conclusion uses only the conditions supplied in the story; unstated background facts do not change those stated requirements.'),
          ('partially_correct',partials[slug]),('relevant_incomplete',case['supporting_evidence'][0]),
          ('contradictory',contradiction),
          ('unsupported_addition',ref+' The fictional committee has already issued an extra 500-credit grant, although the narrative does not state this.'),
          ('plausible_incorrect_reasoning',incorrect)]
        if case['proposed_question_difficulty'] is None:
            categories.append(('appropriate_uncertainty',ref))
        for category,response in categories:
            vid='CV_'+fingerprint(dict(case=case['case_id'],category=category))[:16]
            variants.append(dict(variant_id=vid,case_id=case['case_id'],case_fingerprint=case['case_fingerprint'],context_fingerprint=case['context_fingerprint'],
                dataset_manifest_id=case['dataset_manifest_id'],
                reference_answer_sha256=case['reference_answer_sha256'],response_text=response,response_sha256=text_hash(response),variant_category=category,
                proposed_correctness_category='PROPOSED_CORRECT' if category.startswith('correct') or category in ('reference_equivalent','appropriate_uncertainty') else 'PROPOSED_MATERIALLY_INCORRECT' if category in ('contradictory','plausible_incorrect_reasoning') else 'PROPOSED_PARTIAL_OR_UNSUPPORTED',
                expected_supporting_evidence=case['supporting_evidence'],intended_modification=category,source_kind='constructed_challenge_response',
                authoring_method='AI-assisted controlled response construction; not an observed model output',review_status='PENDING_TWO_INDEPENDENT_REVIEWERS',
                correctness_validated=False,synthetic=False))
    return variants


def csv_file(path,fields,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for row in rows:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items() if k in fields})


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--refresh-drafts',action='store_true');args=p.parse_args()
    folder=ROOT/'benchmarks/authored_v1'
    if folder.exists():
        if not args.refresh_drafts:raise SystemExit('Preserve existing authored version; choose a new explicit version.')
        for path in (folder/'review').rglob('*reviews.csv'):
            with path.open(encoding='utf-8',newline='') as stream:
                if any(r.get('reviewer_id') or r.get('reviewed_at_utc') for r in csv.DictReader(stream)):
                    raise SystemExit('Actual review input exists; refusing draft replacement.')
    cases=make_cases();assert len(cases)==50
    manifest=freeze(cases,dict(dataset='JBP_AI_ASSISTED_AUTHORED_V1',revision='authored-draft-v1'),dict(method='PURPOSEFUL_CONTROLLED_AUTHORING_NOT_SAMPLING',source_record_count=50),code_version='TASK03B_AUTHORING_V1')
    splits,summary=partition(cases)
    for case in cases:case.update(dataset_manifest_id=manifest['dataset_manifest_id'],dataset_content_hash=manifest['core']['dataset_content_hash'],
        dataset_partition=next(k for k in ('development','calibration','held_out') if case['case_id'] in splits[k]))
    variants=make_variants(cases)
    atomic_jsonl(folder/'cases.jsonl',cases);atomic_jsonl(folder/'dataset_manifest.json',[manifest]);atomic_jsonl(folder/'partitions.json',[dict(splits,summary=summary)])
    atomic_jsonl(folder/'controlled_responses/author_key.jsonl',variants)
    materials_fields=['case_id','case_fingerprint','context_fingerprint','reference_answer_sha256','dataset_manifest_id','narrative','question','reference_answer','supporting_evidence','necessary_inference_steps']
    csv_file(folder/'review/materials/cases.csv',materials_fields,cases)
    by_id={r['case_id']:r for r in cases}
    blind=[dict(by_id[v['case_id']],variant_id=v['variant_id'],response_sha256=v['response_sha256'],response_text=v['response_text']) for v in variants]
    csv_file(folder/'review/materials/controlled_answers_blinded.csv',['variant_id','case_id','context_fingerprint','reference_answer_sha256','response_sha256','narrative','question','reference_answer','supporting_evidence','response_text'],blind)
    variant_fields=['variant_id','case_id','case_fingerprint','context_fingerprint','reference_answer_sha256','response_sha256','dataset_manifest_id','reviewer_id','reviewed_at_utc','human_correctness_score','correctness_category','rationale','uncertainty_notes','approval_status']
    blank=[{k:v for k,v in dict(v,dataset_manifest_id=manifest['dataset_manifest_id']).items() if k in variant_fields} for v in variants]
    for role in ('reviewer_A','reviewer_B','adjudicator_C'):
        dest=folder/'review'/role;dest.mkdir(parents=True,exist_ok=True)
        export_template(cases,manifest,dest/'case_reviews.csv')
        csv_file(dest/'controlled_answer_reviews.csv',variant_fields,blank)
    print(json.dumps(dict(cases=len(cases),families=len(FAMILIES),variants=len(variants),variant_cases=len({v['case_id'] for v in variants}),actual_human_reviews=0,manifest=manifest['dataset_manifest_id'])))
