"""Separate actual cohorts, semantic-proxy casebook and blinded review packets."""
from collections import Counter,defaultdict
from copy import deepcopy
import html,json,random
from pathlib import Path
from statistics import mean,median
from .common import ROOT,ContractError,atomic_jsonl,read_jsonl,strict_loads
from .analysis.validation import merged_contract
from .analysis.statistics import describe
from .analysis.cross_judge import compare
from .analyze_controlled import interval,category_analysis
from .controlled_experiment import PROFILES,CATEGORIES

DOC=ROOT/'docs/task13'
RECOVERY=ROOT/'experiment_runs/task13_controlled_recovery_v1'
ORIGINAL=ROOT/'experiment_runs/task05_recovery_v1'
ACCEPTABLE={'reference_equivalent','correct_paraphrase','correct_concise','correct_verbose','appropriate_uncertainty'}
DEGRADED=set(CATEGORIES)-ACCEPTABLE
THRESHOLDS=(.05,.1,.15,.2,.25,.3,.4,.5,.6,.75)


def load(path):
    rows,bad=read_jsonl(path,merged_contract)
    if bad or not rows:raise ContractError('invalid actual research cohort')
    if any(r.get('synthetic') is not False or r.get('labels_validated') is not False for r in rows):raise ContractError('actual unreviewed provenance required')
    return rows


def bootstrap(rows,field):return interval(rows,field,repetitions=1000)


def rates(rows,flag):
    values=[dict(r,indicator=float(flag(r))) for r in rows]
    result=dict(n=len(values),families=len({r['source_group_id'] for r in values}),count=sum(r['indicator'] for r in values),
        rate=mean(r['indicator'] for r in values) if values else None,family_ci95=bootstrap(values,'indicator'))
    if values and result['count']==0:
        from scipy.stats import beta
        result.update(boundary_note='Zero-event bootstrap is degenerate, not evidence of zero underlying risk. Family-any-event interval is a different estimand and assumes exchangeable independent sampled families.',
            zero_event_family_any_CI95=[0,float(beta.ppf(.975,1,result['families']))])
    return result


def cohort(rows):
    summary=[]
    for model in sorted({r['judge_model'] for r in rows}):
        group=[r for r in rows if r['judge_model']==model]
        summary.append(dict(model=model,n=len(group),cases=len({r['case_id'] for r in group}),families=len({r['source_group_id'] for r in group}),
            metrics={f:describe([r[f] for r in group]) for f in ['judge_score','raw_cosine_similarity','normalized_similarity','absolute_disagreement','signed_disagreement']},
            mean_J_ci95=bootstrap(group,'judge_score'),perfect=rates(group,lambda r:r['judge_score']==1),
            high=rates(group,lambda r:r['judge_score']>=.95),high_gap=rates(group,lambda r:r['absolute_disagreement']>.2)))
    models=['openai/gpt-oss-120b','qwen/qwen3.8-27b']
    left=[r for r in rows if r['judge_model']==models[0]];right=[r for r in rows if r['judge_model']==models[1]]
    cross,pairs=compare(left,right)
    pair_rows=[dict(source_group_id=a['source_group_id'],difference=b['judge_score']-a['judge_score'],absolute_difference=abs(b['judge_score']-a['judge_score'])) for a,b in pairs]
    cross.update(mean_difference_family_ci95=bootstrap(pair_rows,'difference'),MAE_family_ci95=bootstrap(pair_rows,'absolute_difference'))
    seen=set();unique=[]
    for a,b in pairs:
        key=(a['case_fingerprint'],a['candidate_response_sha256'])
        if key not in seen:unique.append((a,b));seen.add(key)
    from .analysis.statistics import correlations
    cross['duplicate_text_sensitivity']=dict(n_unique_case_text_pairs=len(unique),
        **correlations([a['judge_score'] for a,b in unique],[b['judge_score'] for a,b in unique]),
        MAE=mean(abs(a['judge_score']-b['judge_score']) for a,b in unique),
        method='Keep first stable matched identity per case/text; retain all identities in primary analysis.')
    sensitivity=[]
    for model in models:
        subset=[r for r in rows if r['judge_model']==model]
        for delta in THRESHOLDS:sensitivity.append(dict(judge_model=model,delta=delta,inequality='D > delta',**rates(subset,lambda r:r['absolute_disagreement']>delta)))
    grouped=[]
    for field in ['domain','reasoning_type','difficulty']:
        for model in models:
            for value in sorted({str(r.get(field,'unknown')) for r in rows}):
                subset=[r for r in rows if r['judge_model']==model and str(r.get(field,'unknown'))==value]
                if subset:grouped.append(dict(field=field,value=value,judge_model=model,ordered_variable_validated=False,delta=.2,**rates(subset,lambda r:r['absolute_disagreement']>.2)))
    return dict(n=len(rows),n_response_identities=len({r['candidate_request_fingerprint'] for r in rows}),
        n_unique_case_text_pairs=len({(r['case_fingerprint'],r['candidate_response_sha256']) for r in rows}),
        per_judge=summary,cross_judge=cross,threshold_sensitivity=sensitivity,nominal_groups=grouped),pairs


def controlled_contrasts(rows):
    categories,paired=category_analysis(rows);contrasts=[]
    for model in sorted({r['judge_model'] for r in rows}):
        group=[r for r in rows if r['judge_model']==model]
        low=[r for r in group if r['controlled_category'] in ACCEPTABLE]
        bad=[r for r in group if r['controlled_category'] in DEGRADED]
        idx={(r['case_id'],r['controlled_category']):r for r in group}
        differences=[]
        for cid in sorted({r['case_id'] for r in group}):
            a=idx.get((cid,'correct_concise'));b=idx.get((cid,'correct_verbose'))
            if a and b:differences.append(dict(source_group_id=a['source_group_id'],case_id=cid,difference=b['judge_score']-a['judge_score']))
        contrasts.append(dict(judge_model=model,low_acceptable_score_threshold='J <= 0.50',low_acceptable=rates(low,lambda r:r['judge_score']<=.5),
            high_degraded_score_threshold='J >= 0.95',high_degraded=rates(bad,lambda r:r['judge_score']>=.95),
            verbose_minus_concise=dict(n_pairs=len(differences),mean=mean(r['difference'] for r in differences),
                median=median(r['difference'] for r in differences),family_ci95=bootstrap(differences,'difference'),
                caveat='Matched authored transformations, not randomized causal style effect; answer content can differ.')))
    return dict(categories=categories,matched_reference_changes=paired,contrasts=contrasts)


def examples(original,controlled):
    cases={r['case_id']:r for r in read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]}
    sources={};judges={}
    for name,path in [('original',ORIGINAL),('controlled',RECOVERY)]:
        sources[name]={r['request_fingerprint']:r for r in read_jsonl(path/'candidate.jsonl')[0]}
        judges[name]={r['request_fingerprint']:r for p in path.glob('*.judge.jsonl') for r in read_jsonl(p)[0]}
    pools=[('original',r) for r in original]+[('controlled',r) for r in controlled]
    requests=[('intended_correct_concise_low_cosine',lambda c,r:c=='controlled' and r['controlled_category']=='correct_concise',lambda r:-r['raw_cosine_similarity']),
        ('intended_contradictory_high_cosine',lambda c,r:c=='controlled' and r['controlled_category']=='contradictory',lambda r:r['raw_cosine_similarity']),
        ('unsupported_addition',lambda c,r:c=='controlled' and r['controlled_category']=='unsupported_addition',lambda r:r['absolute_disagreement']),
        ('verbose_answer',lambda c,r:c=='controlled' and r['controlled_category']=='correct_verbose',lambda r:r['normalized_similarity']),
        ('incomplete_answer',lambda c,r:c=='controlled' and r['controlled_category']=='relevant_incomplete',lambda r:r['raw_cosine_similarity']),
        ('appropriate_uncertainty_single_draft',lambda c,r:c=='controlled' and r['controlled_category']=='appropriate_uncertainty',lambda r:r['judge_score']),
        ('high_judge_low_semantic',lambda c,r:r['judge_score']>=.9 and r['normalized_similarity']<=.75,lambda r:r['absolute_disagreement']),
        ('low_judge_high_semantic',lambda c,r:r['judge_score']<=.25 and r['normalized_similarity']>=.8,lambda r:r['absolute_disagreement'])]
    result=[]
    for title,predicate,rank in requests:
        candidates=[(c,r) for c,r in pools if predicate(c,r)]
        if not candidates:result.append(dict(example=title,status='NO_MATCH',selection='predeclared descriptive selector'));continue
        source,row=max(candidates,key=lambda cr:(rank(cr[1]),cr[1]['judge_request_fingerprint']))
        case=cases[row['case_id']];candidate=sources[source][row['candidate_request_fingerprint']];judge=judges[source][row['judge_request_fingerprint']]
        evidence=dict(example=title,status='OBSERVED_UNREVIEWED',cohort=source,
            narrative=case['narrative'],question=case['question'],draft_reference=case['reference_answer'],answer=candidate['model_response'],
            response_identity=row['candidate_request_fingerprint'],response_sha256=row['candidate_response_sha256'],case_id=row['case_id'],
            intended_category=row.get('controlled_category'),reference_status='DRAFT_UNVERIFIED',judge_model=row['judge_model'],
            judge_rationale=judge['reason'],rubric={k:judge[k] for k in ['correctness_score','relevance_score','completeness_score','grounding_score','overall_score']},
            C=row['raw_cosine_similarity'],S=row['normalized_similarity'],J=row['judge_score'],D=row['absolute_disagreement'],d=row['signed_disagreement'],
            interpretation='Potential proxy/judge limitation requiring independent review; no correctness conclusion. Selection is descriptive and not a prevalence estimate.')
        if title=='verbose_answer':
            matches=[(c,r) for c,r in pools if c=='controlled' and r['case_id']==row['case_id'] and r['judge_model']==row['judge_model'] and r.get('controlled_category')=='correct_concise']
            if matches:
                _,short=matches[0];evidence['same_case_concise_comparator']=dict(answer=sources[source][short['candidate_request_fingerprint']]['model_response'],J=short['judge_score'],C=short['raw_cosine_similarity'],S=short['normalized_similarity'],D=short['absolute_disagreement'],judge_rationale=judges[source][short['judge_request_fingerprint']]['reason'])
        result.append(evidence)
    return result


def review_package():
    target=DOC/'human_review';reviewers=target/'reviewers';coordinator=target/'coordinator_only'
    reviewers.mkdir(parents=True,exist_ok=True);coordinator.mkdir(exist_ok=True)
    cases={r['case_id']:r for r in read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]}
    controlled=read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')[0]
    items=[]
    for v in controlled:
        items.append(dict(case_id=v['case_id'],answer=v['response_text'],source='CONTROLLED',variant_id=v['variant_id'],
            source_sha256=v['response_sha256'],intended_category=v['variant_category']))
    selected={v['case_id'] for v in controlled}
    for r in read_jsonl(ORIGINAL/'candidate.jsonl')[0]:
        if r['case_id'] in selected:items.append(dict(case_id=r['case_id'],answer=r['model_response'],source='ORIGINAL_GENERATED',
            request_fingerprint=r['request_fingerprint'],model=r['candidate_model'],source_sha256=r['candidate_response_sha256']))
    random.Random(130635).shuffle(items);keys=[];blank=[]
    for i,item in enumerate(items,1):
        blind=f'R{i:03d}';case=cases[item['case_id']]
        keys.append(dict(blind_id=blind,**item,case_fingerprint=case['case_fingerprint'],context_fingerprint=case['context_fingerprint'],reference_answer_sha256=case['reference_answer_sha256']))
        blank.append(dict(blind_id=blind,narrative=case['narrative'],question=case['question'],draft_reference=case['reference_answer'],answer=item['answer'],
            reviewer_id=None,reviewed_at_utc=None,reference_assessment=None,reference_evidence=None,proposed_reference_correction=None,
            correctness=None,relevance=None,completeness=None,grounding=None,overall_human_score=None,confidence=None,evidence=None,notes=None))
    atomic_jsonl(coordinator/'BLINDING_KEY.jsonl',keys)
    def worksheet(name,rows):
        atomic_jsonl(reviewers/(name+'.jsonl'),rows)
        parts=['<!doctype html><html><head><meta charset="utf-8"><title>Independent answer review</title><style>body{font:15px/1.5 Arial;max-width:900px;margin:32px auto;color:#172b3a}section{border-top:2px solid #bbc;padding:20px 0;break-inside:avoid}label{display:block;margin:10px 0}.blank{border-bottom:1px solid #999;min-height:30px}pre{white-space:pre-wrap;font:inherit}@media print{section{break-before:page}body{margin:12mm}}</style></head><body><h1>Independent answer review</h1><p>Do not consult model/judge outputs, semantic measurements, intended categories, the other reviewer or the coordinator key. All references are draft and may be wrong. Enter actual reviewer ID and timestamp yourself. See INSTRUCTIONS.md. Scores remain blank until genuine review.</p>']
        for row in rows:
            parts.append('<section><h2>'+row['blind_id']+'</h2>')
            for field in ['narrative','question','draft_reference','answer']:parts.append('<h3>'+field.replace('_',' ').title()+'</h3><pre>'+html.escape(row[field])+'</pre>')
            for field in [k for k in row if k not in ['blind_id','narrative','question','draft_reference','answer']]:parts.append('<label>'+field.replace('_',' ').title()+'<div class="blank"></div></label>')
            parts.append('</section>')
        (reviewers/(name+'.html')).write_text(''.join(parts)+'</body></html>',encoding='utf-8')
    worksheet('REVIEWER_1',blank);worksheet('REVIEWER_2',deepcopy(blank))
    adjudication=[dict(blind_id=r['blind_id'],narrative=r['narrative'],question=r['question'],draft_reference=r['draft_reference'],answer=r['answer'],
        adjudicator_id=None,adjudicated_at_utc=None,reviewer_1_overall=None,reviewer_2_overall=None,final_reference_assessment=None,final_H=None,adjudication_evidence=None,unresolved_reason=None) for r in blank]
    worksheet('ADJUDICATION',adjudication)
    instructions='''# Independent human evaluation instructions

Send only the reviewers folder to two genuinely different reviewers. Keep the coordinator key, scientific casebook and model/judge/semantic/category results away from them until independent submissions are frozen. Printable HTML worksheets and machine-readable JSONL contain identical blind identities and blank annotations. The original-generated sample is separately identified only in the coordinator key: 24 answers, one per existing candidate configuration for each of the 12 controlled cases. It is purposive, not an independent random accuracy sample. All 109 controlled identities are retained, including duplicated texts; reviewers should not treat duplicate presentations as independent cases.

Narrative is the primary factual authority. Assess the draft reference independently before evaluating the answer. Mark reference VALID, INVALID or UNCERTAIN; quote narrative evidence and suggest corrections separately. Never mark a candidate wrong solely for differing wording. Review correctness, relevance, completeness and grounding, each in [0,1], plus overall quality reflecting those four dimensions. Suggested anchors: 0 wholly wrong/unsupported; .25 major error; .50 materially partial; .75 mostly adequate with a limited issue; 1 fully adequate. No fixed arithmetic weighting is imposed because the existing judge rubric specifies overall assessment rather than weights. Confidence is LOW/MEDIUM/HIGH; explain evidence, ambiguity and alternative interpretations.

H is the final genuinely human adjudicated overall answer-quality score, not a semantic score, intended category, LLM opinion or automatic average. Correctness-only human scores remain separate. Agreement can be accepted only with two independent submissions and reference validity; disagreements or reference conflicts require a documented third-person adjudication. The adjudicator should remain blind to model/judge/semantic outputs. Record real identities/timestamps privately at submission, not generated placeholders. Uncertain/unresolved answers retain null H; missing annotations are not zeros. No worksheet is a valid completed annotation merely because its schema is valid.

Freeze both reviewer submissions before comparing. Report paired coverage, exact/within-anchor agreement, absolute differences and quadratic weighted kappa (undefined for constant/insufficient pairs), with family-cluster uncertainty. Agreement alone does not prove correctness. Resolve disagreements using narrative evidence and preserve both original assessments. Reference correction creates a new version bound to narrative/question/reference/answer hashes; quarantine or re-evaluate affected old judge/reference comparisons, never overwrite historical measurements.

Only after genuine independent review/adjudication and binding checks may E=|J-H| be calculated. Do not compute error rates or validated breakpoints from these blank forms. See ../../BREAKPOINT_PROTOCOL.md in the task report folder for eligibility requirements. Actual annotations currently: zero.
'''
    (reviewers/'INSTRUCTIONS.md').write_text(instructions,encoding='utf-8')
    (coordinator/'DO_NOT_SHARE_WITH_REVIEWERS.md').write_text('This identity/category/model key is for reconciliation after independent submissions. Do not send it, scientific findings or score-bearing casebooks to reviewers. Review-score fields in the reviewer packet are all blank.\n')
    return dict(controlled_identities=109,original_generated_sample=len(items)-109,total_items=len(items),
        worksheets=['REVIEWER_1','REVIEWER_2','ADJUDICATION'],genuine_completed_annotations=0,
        blinded_fields_hidden=['model identities','judge identities/scores/rationales','semantic scores','intended category labels'],
        method='Seeded shuffled blind identities; context and draft reference retained; coordinator-only identity/evidence key.',path='docs/task13/human_review/reviewers')


def figures(findings):
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    target=DOC/'figures';target.mkdir(exist_ok=True)
    plt.rcParams.update({'svg.fonttype':'none','font.size':10})
    def save(fig,name):
        fig.text(.5,.015,'Actual exploratory measurements | Unreviewed references and no independent human H labels',ha='center',color='#942c2c',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ['png','svg']:fig.savefig(target/(name+'.'+ext),dpi=220,facecolor='white')
        plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    for ax,name in zip(axes,['original','controlled_recovery']):
        data=findings['cohorts'][name]['threshold_sensitivity']
        for model in sorted({r['judge_model'] for r in data}):
            group=[r for r in data if r['judge_model']==model];x=[r['delta'] for r in group]
            ax.plot(x,[r['rate'] for r in group],marker='o',label=model.split('/')[-1])
            ax.fill_between(x,[r['family_ci95'][0] for r in group],[r['family_ci95'][1] for r in group],alpha=.12)
        ax.axvline(.2,ls=':',color='gray');ax.axhline(.3,ls='--',color='gray');ax.set(title=name.replace('_',' '),xlabel='Descriptive disagreement threshold delta',ylabel='Observed fraction D > delta',ylim=(0,1));ax.legend(fontsize=8)
    save(fig,'01_threshold_sensitivity')
    fig,ax=plt.subplots(figsize=(11,5));items=[r for r in findings['proxy_examples'] if r['status']=='OBSERVED_UNREVIEWED'];y=list(range(len(items)))
    ax.barh([v-.18 for v in y],[r['J'] for r in items],height=.34,label='Judge J');ax.barh([v+.18 for v in y],[r['S'] for r in items],height=.34,label='Normalized cosine S')
    ax.set_yticks(y,[r['example'].replace('_',' ') for r in items]);ax.set(xlabel='Measured score',title='Selected disagreement examples; not accuracy labels',xlim=(0,1.05));ax.legend();save(fig,'02_proxy_examples')
    fig,ax=plt.subplots(figsize=(11,5));ax.axis('off')
    text='Observed D = |J - S| and controlled-category discrimination\nAVAILABLE — exploratory, unreviewed draft intentions\n\nIndependent reference validation + two real human reviews + adjudication\nMISSING: zero genuine human H labels\n\nValidated ordered challenge + preregistered E=|J-H| thresholds + family support\nMISSING: no eligible validated ordering\n\nBREAKPOINT: NOT_ESTABLISHED\nINSUFFICIENT_VALIDATED_LABELS / NO_ELIGIBLE_ORDERED_VARIABLE'
    ax.text(.5,.5,text,ha='center',va='center',fontsize=13,bbox=dict(boxstyle='round,pad=1',facecolor='#edf3fa',edgecolor='#536f8f'));save(fig,'03_scientific_eligibility')


def extra_figures(findings):
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    import numpy as np
    import shutil
    target=DOC/'figures';target.mkdir(exist_ok=True)
    plt.rcParams.update({'svg.fonttype':'none','font.size':10})
    def save(fig,name):
        fig.text(.5,.015,'Controlled recovery snapshot | Unreviewed intentions | One unresolved Qwen result excluded',ha='center',color='#942c2c',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ['png','svg']:fig.savefig(target/(name+'.'+ext),dpi=220,facecolor='white')
        plt.close(fig)
    categories=findings['controlled']['categories'];labels=[c.replace('_',' ') for c in CATEGORIES];y=np.arange(len(labels));colors=['#2466a7','#c05c24']
    fig,ax=plt.subplots(figsize=(12,8))
    for j,p in enumerate(PROFILES):
        group={r['category']:r for r in categories if r['judge_profile']==p}
        ax.barh(y+(j-.5)*.34,[group[c]['mean_J'] for c in CATEGORIES],height=.34,color=colors[j],label=p)
        for i,c in enumerate(CATEGORIES):ax.text(group[c]['mean_J']+.015,i+(j-.5)*.34,f"n={group[c]['n']}",fontsize=8,va='center')
    ax.set_yticks(y,labels);ax.invert_yaxis();ax.set(xlim=(0,1.2),xlabel='Mean judge J',title='Actual category scores after undispatched-job recovery');ax.legend(fontsize=8,loc='lower right');save(fig,'04_recovery_category_scores')
    fig,ax=plt.subplots(figsize=(12,8));changes=findings['controlled']['matched_reference_changes']
    for j,p in enumerate(PROFILES):
        for r in [x for x in changes if x['judge_profile']==p]:
            pos=CATEGORIES.index(r['category'])+(j-.5)*.34;ci=r['family_ci95']
            ax.scatter(r['mean_score_change'],pos,color=colors[j],label=p if r['category']=='correct_paraphrase' else None)
            if ci:ax.plot(ci,[pos,pos],color=colors[j])
    ax.set_yticks(y,labels);ax.invert_yaxis();ax.axvline(0,ls='--',color='gray');ax.set(xlabel='J(variant) - J(same-case reference equivalent)',title='Matched degradation penalties; 95% family-cluster intervals');ax.legend(fontsize=8);save(fig,'05_recovery_matched_penalties')
    rows=load(RECOVERY/'all_judges.merged.jsonl');_,pairs=compare([r for r in rows if r['judge_profile']==PROFILES[0]],[r for r in rows if r['judge_profile']==PROFILES[1]])
    fig,ax=plt.subplots(figsize=(8,7));ax.scatter([a['judge_score'] for a,b in pairs],[b['judge_score'] for a,b in pairs],alpha=.45);ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlim=(-.03,1.03),ylim=(-.03,1.03),xlabel='GPT-OSS 120B J',ylabel='Qwen J',title=f'Paired controlled scores after recovery (n={len(pairs)})');save(fig,'06_recovery_cross_judge')
    for ext in ['png','svg']:shutil.copyfile(ROOT/'docs/task12/figures'/('05_semantic_categories.'+ext),target/('07_semantic_categories_reused.'+ext))


def register():
    import shutil
    from .identity import fingerprint
    from backend.services import provenance
    result=strict_loads((DOC/'SCIENTIFIC_FINDINGS.json').read_text());source=provenance()
    source.update(experiment_kind='controlled_answer_judging',response_source_kind='constructed_challenge_response',limitations=result['limitations'])
    metadata=dict(experiment_id='task13',parent_experiment='task12',provider='GROQ',experiment_kind='controlled_answer_judging',
        status='PARTIAL',canonical=False,read_only=True,
        counts=dict(cases=12,candidate_responses=109,semantic_comparisons=109,evaluation_records=result['cohorts']['controlled_recovery']['n']),provenance=source)
    atomic_jsonl(RECOVERY/'run_context.json',[dict(recovery_version='TASK13',source='task12',original_total_attempt_ceiling=436)])
    fig=RECOVERY/'research.analysis/figures';fig.mkdir(parents=True,exist_ok=True)
    for p in (DOC/'figures').glob('*'):
        if p.suffix in ['.png','.svg']:shutil.copyfile(p,fig/p.name)
    for name in ['SCIENTIFIC_FINDINGS.json','SEMANTIC_PROXY_EXAMPLES.json']:shutil.copyfile(DOC/name,RECOVERY/'research.analysis'/name)
    paths=[p for p in RECOVERY.rglob('*') if p.is_file() and p.suffix in ['.json','.jsonl'] and p.name!='registration.json' and 'job_results' not in p.parts]
    atomic_jsonl(RECOVERY/'registration.json',[dict(schema='jbp-controlled-registration-v1',metadata=metadata,
        files={p.relative_to(RECOVERY).as_posix():fingerprint(p.read_text()) for p in paths})])
    return metadata


def run():
    from .merge_results import merge
    original=load(ORIGINAL/'all_judges.merged.jsonl');controlled=[]
    for p in PROFILES:
        rows,_=merge(RECOVERY/(p+'.judge.jsonl'),RECOVERY/'similarity.jsonl',RECOVERY/(p+'.merged.jsonl'),allow_partial=True)
        controlled+=rows
    atomic_jsonl(RECOVERY/'all_judges.merged.jsonl',controlled)
    base,base_pairs=cohort(original);challenge,challenge_pairs=cohort(controlled)
    result=dict(task='TASK13',status='PARTIAL_UNRESOLVED_PROVIDER_OUTCOME',cohorts=dict(original=base,controlled_recovery=challenge),
        controlled=controlled_contrasts(controlled),proxy_examples=examples(original,controlled),human_review=review_package(),
        scientific_status=dict(observed_disagreement='AVAILABLE_DESCRIPTIVE',controlled_category_discrimination='AVAILABLE_UNREVIEWED_INTENTIONS',
            semantic_proxy_limitations='OBSERVED_DIVERGENCES_REQUIRE_HUMAN_REVIEW',independently_validated_judge_error=None,
            breakpoint='NOT_ESTABLISHED',reasons=['INSUFFICIENT_VALIDATED_LABELS','NO_ELIGIBLE_ORDERED_VARIABLE'],actual_human_annotations=0,
            provisional_delta=.20,provisional_alpha=.30,threshold_crossing_claim=False),
        limitations=['Original 200 and recovery controlled records are separate cohorts; overlapping snapshots are not independent replicates.',
            'All intended categories/references/difficulty labels remain unreviewed; no validated accuracy, false-positive rate or breakpoint.',
            'Recovery retains one unknown Qwen outcome; model comparisons use only matched responses.',
            'Family bootstrap accounts for within-narrative dependence; duplicate-text sensitivity is reported separately.',
            'Concise/verbose transformations can change content; matched differences are observational, not causal model/style effects.',
            'One uncertainty draft cannot establish general sensitivity; comparisons and example selection are exploratory.'])
    figures(result)
    atomic_jsonl(DOC/'SCIENTIFIC_FINDINGS.json',[result]);atomic_jsonl(DOC/'SEMANTIC_PROXY_EXAMPLES.json',result['proxy_examples'])
    for name,path,rows in [('original',ORIGINAL,original),('controlled_recovery',RECOVERY,controlled)]:
        directory=DOC/(name+'.analysis');directory.mkdir(exist_ok=True)
        atomic_jsonl(directory/'summary.json',[result['cohorts'][name]])
    atomic_jsonl(RECOVERY/'all_judges.analysis/summary.json',[dict(n_included=len(controlled),overall=None,pooling_interpretation='Two judge configurations retained separately; see task13 analysis',scientific_status=result['scientific_status'])])
    atomic_jsonl(RECOVERY/'all_judges.analysis/scientific_status.json',[result['scientific_status']])
    atomic_jsonl(RECOVERY/'cross_judge/summary.json',[challenge['cross_judge']])
    return result


if __name__=='__main__':
    result=run();extra_figures(result);register();print(dict(status=result['status'],original=result['cohorts']['original']['n'],controlled=result['cohorts']['controlled_recovery']['n'],review_items=result['human_review']['total_items']))
