"""Blinded review preparation and strict import; never creates human labels."""
import argparse,csv,hashlib,json,math,random,shutil
from pathlib import Path
from datetime import datetime
from .common import ROOT,ContractError,read_jsonl
from .identity import text_hash

BASE=ROOT/'docs/task14d/HUMAN_VALIDATION'
RUBRIC='JBP-HUMAN-14D-v1'
SCORES=['correctness','relevance','completeness','grounding','overall_human_score']
FIELDS=['review_id','rubric_version','narrative','question','draft_reference','candidate_answer',*SCORES,'confidence','supporting_explanation','reference_assessment','reference_evidence','reviewer_id','reviewed_at_utc','independence_attestation']
def load(p):
    rows,bad=read_jsonl(p)
    if bad:raise ContractError('Malformed review source')
    return rows
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def write_csv(p,rows,fields=FIELDS):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def prepare():
    cases={r['case_id']:r for r in load(ROOT/'benchmarks/authored_v1/cases.jsonl')};rng=random.Random(1435)
    control=load(ROOT/'experiment_runs/task13_controlled_recovery_v1/candidate.jsonl')
    distinct={}
    for r in sorted(control,key=lambda r:(r['controlled_category'],r['request_fingerprint'])):distinct.setdefault((r['case_id'],r['model_response']),r)
    control=list(distinct.values())
    shesh=load(ROOT/'docs/task12b_stage_b/cumulative_50/candidate.jsonl')
    original=load(ROOT/'experiment_runs/task05_recovery_v1/candidate.jsonl')
    merged=load(ROOT/'experiment_runs/task13_controlled_recovery_v1/all_judges.merged.jsonl')+load(ROOT/'docs/task12b_stage_b/cumulative_50/all_judges.merged.jsonl')+load(ROOT/'experiment_runs/task05_recovery_v1/all_judges.merged.jsonl')
    by_fp={}
    for r in merged:by_fp.setdefault(r['candidate_request_fingerprint'],[]).append(r)
    old=load(ROOT/'docs/task13/human_review/coordinator_only/BLINDING_KEY.jsonl');old_ids={(r['case_id'],r['answer']):r['blind_id'] for r in old}
    chosen=[];seen=set()
    def add(r,stratum,population,selected):
        key=(r['case_id'],r['model_response'])
        if key in seen:return False
        seen.add(key);chosen.append(dict(row=r,stratum=stratum,population=population,selected=selected));return True
    categories=sorted({r['controlled_category'] for r in control})
    for category in categories:
        pool=sorted({(r['case_id'],r['model_response']):r for r in control if r['controlled_category']==category}.values(),key=lambda r:r['request_fingerprint'])
        rng.shuffle(pool);n=min(len(pool),4 if category in {'reference_equivalent','correct_paraphrase'} else 3)
        for r in pool[:n]:add(r,'representative_controlled:'+category,len(pool),n)
    assert len(chosen)==30
    pool=[r for r in sorted(shesh,key=lambda r:r['request_fingerprint']) if (r['case_id'],r['model_response']) not in seen];rng.shuffle(pool)
    for r in pool[:10]:add(r,'representative_sheshnag',len(pool),10)
    assert len(chosen)==40
    for label,pool in [('original',original),('sheshnag',shesh)]:
        ordered=sorted(pool,key=lambda r:(-max(m['absolute_disagreement'] for m in by_fp[r['request_fingerprint']]),r['request_fingerprint']))
        count=0
        for r in ordered:
            if add(r,'diagnostic_'+label,len(pool),4):count+=1
            if count==4:break
    assert len(chosen)==48
    rng.shuffle(chosen);public=[];mapping=[]
    for i,item in enumerate(chosen):
        r=item['row'];case=cases[r['case_id']];rid=f'HV14D{i+1:03d}'
        context=dict(review_id=rid,rubric_version=RUBRIC,narrative=case['narrative'],question=case['question'],draft_reference=case['reference_answer'],candidate_answer=r['model_response'])
        public.append({k:context.get(k,'') for k in FIELDS})
        mapping.append(dict(review_id=rid,case_id=r['case_id'],source_group_id=case['source_group_id'],candidate_request_fingerprint=r['request_fingerprint'],answer_sha256=text_hash(r['model_response']),old_task13_blind_id=old_ids.get((r['case_id'],r['model_response'])),stratum=item['stratum'],population_n=item['population'],sample_n=item['selected'],automatic_records=by_fp[r['request_fingerprint']]))
    for name in ['REVIEWER_A','REVIEWER_B','ADJUDICATION']:
        for extension in ['.csv','.xlsx']:
            existing=BASE/(name+extension)
            if existing.exists() and any(any(str(r.get(k,'')).strip() for k in SCORES) for r in read_sheet(existing)):raise ContractError('Entered human assessments already exist; preserve the worksheets')
    if (BASE/'review_items.json').exists() and json.loads((BASE/'review_items.json').read_text(encoding='utf-8'))!=public:raise ContractError('Frozen review selection changed')
    for name in ['REVIEWER_A','REVIEWER_B','ADJUDICATION']:write_csv(BASE/(name+'.csv'),public)
    dump(BASE/'COORDINATOR_ONLY/selection.json',dict(seed=1435,rubric_version=RUBRIC,representative_n=40,diagnostic_n=8,items=mapping))
    dump(BASE/'review_items.json',public)
    dump(BASE/'HUMAN_VALIDATION_STATUS.json',dict(status='HUMAN_VALIDATION_PENDING',prepared_items=48,representative_items=40,diagnostic_items=8,genuine_reviewers=0,completed_annotations=0,reviewer_agreement=None,judge_vs_human=None,semantic_vs_human=None,breakpoint='NOT_ESTABLISHED'))
    return public

def read_sheet(path):
    if path.suffix.lower()=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    if path.suffix.lower()!='.xlsx':raise ContractError('CSV or XLSX required')
    import zipfile,xml.etree.ElementTree as E
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():strings=[''.join(t.itertext()) for t in E.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
        table=[]
        for row in E.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('s:sheetData/s:row',ns):
            cells={}
            for c in row.findall('s:c',ns):
                letters=''.join(ch for ch in c.attrib['r'] if ch.isalpha());index=0
                for ch in letters:index=index*26+ord(ch)-64
                if c.find('s:f',ns) is not None:raise ContractError('Review scores must be entered values, not formulas')
                v=c.find('s:v',ns);value=v.text if v is not None else ''
                if c.get('t')=='s':value=strings[int(value)]
                elif c.get('t')=='inlineStr':value=''.join(c.find('s:is',ns).itertext())
                cells[index-1]=value or ''
            table.append([cells.get(i,'') for i in range(max(cells,default=-1)+1)])
    if not table:return []
    headers=table[0]
    return [dict(zip(headers,row+['']*(len(headers)-len(row)))) for row in table[1:] if any(row)]

def validate(rows,expected,allow_subset=False,reviewer_role=None):
    if not rows or (not allow_subset and len(rows)!=len(expected)) or len({r.get('review_id') for r in rows})!=len(rows):raise ContractError('Missing or duplicate review IDs')
    result={};identities=set();allowed={0,.25,.5,.75,1}
    for row in rows:
        row=dict(row)
        if not row.get('reviewer_id') and reviewer_role:row['reviewer_id']=reviewer_role
        rid=row.get('review_id');base=expected.get(rid)
        if base is None or any(str(row.get(k,''))!=str(base[k]) for k in FIELDS[:6]):raise ContractError('Unexpected review item, changed context or incompatible rubric')
        values=[]
        for key in SCORES:
            try:v=float(row[key])
            except (ValueError,KeyError,TypeError):raise ContractError('Missing human score') from None
            if not math.isfinite(v) or v not in allowed:raise ContractError('Human scores must use the preregistered 0/.25/.5/.75/1 scale')
            values.append(v)
        try:confidence=int(row['confidence']);stamp=datetime.fromisoformat(row['reviewed_at_utc'])
        except (ValueError,KeyError):raise ContractError('Actual confidence and completion timestamp required') from None
        if confidence not in range(1,6) or stamp.tzinfo is None or not row.get('reviewer_id','').strip() or len(row.get('supporting_explanation','').strip())<10 or str(row.get('independence_attestation','')).strip().upper()!='YES':raise ContractError('Independent completion evidence required')
        if row.get('reference_assessment') not in {'supported','uncertain','incorrect'} or not row.get('reference_evidence','').strip():raise ContractError('Independent reference validation required')
        identities.add(row['reviewer_id']);result[rid]=dict(row,H=sum(values[:4])/4)
    if len(identities)!=1:raise ContractError('One actual reviewer identity per worksheet required')
    return result,next(iter(identities))

def run_import(a,b,output,adjudication=None,*,synthetic=False,reviewer_role_a=None,reviewer_role_b=None):
    from .reproduce_main_results import human_metrics
    expected={r['review_id']:r for r in json.loads((BASE/'review_items.json').read_text(encoding='utf-8'))}
    aa,ia=validate(read_sheet(a),expected,reviewer_role=reviewer_role_a);bb,ib=validate(read_sheet(b),expected,reviewer_role=reviewer_role_b)
    if ia==ib:raise ContractError('Two distinct independent reviewers required')
    adj={}
    if adjudication:adj,_=validate(read_sheet(adjudication),expected,allow_subset=True)
    selection=json.loads((BASE/'COORDINATOR_ONLY/selection.json').read_text(encoding='utf-8'));merged=[];pending=[]
    for item in selection['items']:
        rid=item['review_id'];ra,rb=aa[rid],bb[rid]
        disputed=any(abs(float(ra[k])-float(rb[k]))>.25 for k in SCORES[:4]) or ra['reference_assessment']!=rb['reference_assessment']
        if disputed and rid not in adj:pending.append(rid);continue
        h=adj[rid]['H'] if disputed else (ra['H']+rb['H'])/2
        reference=adj[rid]['reference_assessment'] if disputed else ra['reference_assessment']
        for automatic in item['automatic_records']:merged.append(dict(automatic,review_id=rid,H=h,human_reference_assessment=reference,human_source='genuine_adjudication' if disputed else 'independent_reviewer_mean',sampling_stratum=item['stratum']))
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    for source in [a,b,*([adjudication] if adjudication else [])]:
        raw=source.read_bytes();dest=output/'original_submissions'/f'{hashlib.sha256(raw).hexdigest()}{source.suffix}'
        dest.parent.mkdir(exist_ok=True)
        if dest.exists() and dest.read_bytes()!=raw:raise ContractError('Preserved submission changed')
        if not dest.exists():dest.write_bytes(raw)
    report=human_metrics(merged,list(aa.values()),list(bb.values()))
    panels={}
    for panel in ['representative','diagnostic']:
        ids={item['review_id'] for item in selection['items'] if item['stratum'].startswith(panel)}
        rr=[r for r in merged if r['review_id'] in ids]
        panels[panel]=dict(prepared_items=len(ids),resolved_items=len({r['review_id'] for r in rr}),pending_items=sorted(ids&set(pending)),reviewer_agreement=human_metrics(rr, [aa[k] for k in sorted(ids)], [bb[k] for k in sorted(ids)]).get('reviewer_agreement'))
        if panel=='diagnostic':
            from .reproduce_main_results import cluster_summary
            panels[panel]['descriptive_per_judge']={model:dict(n=len(ss),judge_MAE=cluster_summary(ss,[abs(r['judge_score']-r['H']) for r in ss]),semantic_MAE=cluster_summary(ss,[abs(r['normalized_similarity']-r['H']) for r in ss])) for model in sorted({r['judge_model'] for r in rr}) for ss in [[r for r in rr if r['judge_model']==model]]}
    report['panels']=panels
    report.update(status='HUMAN_REVIEWS_IMPORTED_PENDING_ADJUDICATION' if pending else 'HUMAN_REVIEWS_IMPORTED',reviewers=2,completed_annotations=len(aa)+len(bb),pending_adjudication_ids=pending,rubric_version=RUBRIC,breakpoint='NOT_ESTABLISHED',synthetic=synthetic,provenance='SOFTWARE_TEST_FIXTURES' if synthetic else 'OWNER_SUPPLIED_REVIEWER_ATTESTATIONS; human identities and independence cannot be independently proven by software')
    dump(output/'human_joined_records.json',merged)
    report['joined_records_sha256']=hashlib.sha256((output/'human_joined_records.json').read_bytes()).hexdigest()
    report['original_submission_hashes']=[hashlib.sha256(p.read_bytes()).hexdigest() for p in [a,b,*([adjudication] if adjudication else [])]]
    report['reviewer_roles']=[ia,ib];report['identity_basis']='SOFTWARE_TEST_FIXTURE_ROLES' if synthetic else 'Owner supplied completed genuine A/B worksheets; anonymous roles explicitly bound at import. Personal identities undisclosed.'
    report['consensus_rule']='Mean of independently derived H only when no rubric dimension differs by more than0.25 and reference assessments agree; otherwise pending genuine adjudication.'
    dump(output/'human_analysis.json',report)
    if not synthetic:dump(BASE/'HUMAN_VALIDATION_STATUS.json',dict(status=report['status'],prepared_items=len(expected),genuine_reviewers=2,completed_annotations=report['completed_annotations'],pending_adjudication=len(pending),reviewer_agreement=report.get('reviewer_agreement'),breakpoint='NOT_ESTABLISHED',analysis_directory=str(output)))
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--reviewer-a',type=Path);p.add_argument('--reviewer-b',type=Path);p.add_argument('--reviewer-role-a');p.add_argument('--reviewer-role-b');p.add_argument('--adjudication',type=Path);p.add_argument('--output',type=Path,default=BASE/'completed_analysis');args=p.parse_args(argv)
    if args.prepare:prepare();print('Prepared 40 representative + 8 diagnostic blinded items; no human labels created.');return 0
    if not args.reviewer_a or not args.reviewer_b:print('HUMAN_VALIDATION_PENDING: supply two independently completed worksheets.');return 0
    report=run_import(args.reviewer_a,args.reviewer_b,args.output,args.adjudication,reviewer_role_a=args.reviewer_role_a,reviewer_role_b=args.reviewer_role_b);print(json.dumps({k:v for k,v in report.items() if k not in {'joined','per_record','per_judge'}}));return 0
if __name__=='__main__':raise SystemExit(main())
