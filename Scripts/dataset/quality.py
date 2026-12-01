"""Grounding review gates and aggregate-only dataset reporting."""
from collections import Counter
from pathlib import Path
from Scripts.common import text


def assess_qa(case):
    try:
        text(case.get('question'),'question');text(case.get('reference_answer'),'reference_answer')
    except ValueError:
        return dict(qa_quality_version='qa-qc-v1',qa_quality_status='REJECTED',qa_semantic_validation_status='NOT_ASSESSED',
                    qa_quality_reasons=['MISSING_OR_INVALID_QA_FIELDS'])
    if not isinstance(case.get('narrative'),str) or not case['narrative'].strip():
        return dict(qa_quality_version='qa-qc-v1',qa_quality_status='INSUFFICIENT_EVIDENCE',qa_semantic_validation_status='NOT_ASSESSED',
                    qa_quality_reasons=['MISSING_NARRATIVE_EVIDENCE'])
    from .annotation import verify_receipt
    accepted=case.get('labels_validated') is True and verify_receipt(case)
    return dict(qa_quality_version='qa-qc-v1',qa_quality_status='ACCEPTED' if accepted else 'NEEDS_REVIEW',
                qa_semantic_validation_status='INDEPENDENT_REVIEW_RECORDS_BOUND' if accepted else 'NOT_INDEPENDENTLY_VERIFIED',
                qa_quality_reasons=[] if accepted else ['SYNTAX_IS_NOT_GROUNDING','ANSWERABILITY_EVIDENCE_UNSUPPORTED_CLAIMS_AND_UNCERTAINTY_REQUIRE_REVIEW'])


def aggregate(cases,preprocessing,partition_summary):
    fields=('domain','subreddit','suitability_status','reasoning_validation_status','difficulty_validation_status','redaction_status','language_status')
    return dict(synthetic=bool(cases) and all(r.get('synthetic') for r in cases),case_count=len(cases),
        distributions={key:dict(Counter(str(r.get(key,'unknown')) for r in cases)) for key in fields},
        narrative_lengths=[len(r['narrative']) for r in cases],
        title_lengths=[r.get('title_length') for r in cases if isinstance(r.get('title_length'),int)],
        preprocessing=preprocessing,partition_summary=partition_summary,
        reasoning_proposals=sum(r.get('proposed_reasoning_type','unknown')!='unknown' for r in cases),
        proposed_difficulty_count=sum(r.get('proposed_question_difficulty') is not None for r in cases),
        reviewed_difficulty_count=sum(r.get('labels_validated') is True for r in cases),
        human_review_progress=dict(actual_reviewed_cases=sum(r.get('labels_validated') is True for r in cases),
                                   pending_cases=sum(r.get('labels_validated') is not True for r in cases)),
        missing_metadata={key:sum(r.get(key) in (None,'','unknown','UNKNOWN') for r in cases) for key in ('domain','subreddit','source_revision','reasoning_type','proposed_question_difficulty')},
        interpretation='Heuristic proposals are not independently validated narrative/question labels.')


def figures(summary,output):
    import matplotlib
    matplotlib.use('Agg',force=True)
    import matplotlib.pyplot as plt
    output=Path(output)
    for ext in ('png','svg'):(output/ext).mkdir(parents=True,exist_ok=True)
    specs={
        '01_domain':('Heuristic domain distribution',summary['distributions']['domain']),
        '02_subreddit':('Subreddit distribution',summary['distributions']['subreddit']),
        '03_narrative_length':('Redacted narrative length',summary['narrative_lengths']),
        '04_title_length':('Redacted title length',summary['title_lengths']),
        '05_filtering_funnel':('Filtering and retention accounting',{'input':summary['preprocessing']['input_rows'],'processed':summary['preprocessing']['processed_rows'],'excluded':summary['preprocessing']['excluded_rows']}),
        '06_duplicates_exclusions':('Exclusion reasons',summary['preprocessing']['exclusion_counts']),
        '07_privacy':('Privacy screening flags (not exhaustive)',summary['preprocessing']['privacy_flag_counts']),
        '08_suitability':('Heuristic suitability status',summary['distributions']['suitability_status']),
        '09_reasoning_coverage':('Reasoning proposal/review coverage',summary['distributions']['reasoning_validation_status']),
        '10_difficulty_coverage':('Difficulty annotation coverage',{'proposed_unreviewed':summary['proposed_difficulty_count'],'reviewed':summary['reviewed_difficulty_count'],'unknown':summary['case_count']-summary['proposed_difficulty_count']}),
        '11_review_progress':('Actual human-review progress',summary['human_review_progress']),
        '12_partitions':('Dataset partition counts (review is an overlay)',summary['partition_summary']['counts']),
        '13_missing_metadata':('Missing/unknown metadata',summary['missing_metadata']),
        '14_annotation_agreement':('Independent annotation agreement',None)}
    manifest=[]
    plt.rcParams.update({'svg.fonttype':'none','figure.facecolor':'white','axes.facecolor':'white','font.size':10})
    for name,(title,values) in specs.items():
        if values is None or not values:
            manifest.append(dict(id=name,status='SKIPPED',reason='No actual independent reviews' if values is None else 'No observations in this category'));continue
        fig,ax=plt.subplots(figsize=(9,5.6))
        if isinstance(values,list):
            ax.hist(values,bins=20,color='#31688e',edgecolor='white');ax.set(xlabel='Characters',ylabel='Cases')
        else:
            import textwrap
            data=sorted(values.items(),key=lambda pair:(-pair[1],pair[0]))[:15]
            ax.barh(range(len(data)),[x[1] for x in data],color='#31688e')
            ax.set(yticks=range(len(data)),yticklabels=['\n'.join(textwrap.wrap(k,30)) for k,_ in data],xlabel='Count')
        ax.set_title(title+'\nHeuristic/preliminary labels; no reviewed difficulty distribution asserted')
        ax.set_xlim(left=0);ax.grid(axis='x',alpha=.15)
        if summary['synthetic']:fig.text(.5,.015,'SYNTHETIC TEST DATA — NOT EXPERIMENTAL RESULTS',ha='center',color='#a52424',fontsize=9,weight='bold')
        fig.tight_layout(rect=(0,.055,1,1))
        for ext in ('png','svg'):fig.savefig(output/ext/(name+'.'+ext),dpi=300,facecolor='white')
        plt.close(fig)
        manifest.append(dict(id=name,status='GENERATED',png=f'figures/png/{name}.png',svg=f'figures/svg/{name}.svg',synthetic_watermark=summary['synthetic']))
    return manifest
