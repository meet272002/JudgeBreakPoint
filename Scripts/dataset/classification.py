"""Transparent proposals, never automatic human/semantic validation."""
import re
from .schema import configuration,DOMAIN_VERSION,REASONING_VERSION,DIFFICULTY_VERSION


def domain(subreddit):
    value=(subreddit or '').strip().removeprefix('r/').lower()
    config=configuration('domains_v1.json')
    assigned=next((label for label,names in config['domains'].items() if value in names),'unknown')
    return dict(domain=assigned,domain_method='subreddit_mapping' if assigned!='unknown' else 'no_supported_mapping',
                domain_mapping_version=DOMAIN_VERSION,domain_status='HEURISTIC_PROPOSAL' if assigned!='unknown' else 'UNKNOWN',
                domain_uncertainty='Not probabilistically calibrated; content may differ from subreddit topic.')


def suitability(narrative,privacy=None):
    privacy=privacy or {}
    words=narrative.split();sentences=[s for s in re.split(r'[.!?]+',narrative) if s.strip()]
    constraints=len(re.findall(r'\b(?:must|only|before|after|because|but|while|unless|if|however|cannot)\b',narrative,re.I))
    reasons=[]
    if not words or narrative.strip().lower() in ('[deleted]','[removed]'):
        status='UNSUITABLE';reasons=['EMPTY_OR_REMOVED']
    elif privacy.get('exclusion_reasons') or privacy.get('human_review_required'):
        status='HUMAN_REVIEW_REQUIRED';reasons=['PRIVACY_OR_INJECTION_SCREEN']
    elif len(words)<12:
        status='UNSUITABLE';reasons=['INSUFFICIENT_OBVIOUS_TEXTUAL_EVIDENCE']
    elif re.search(r'\b(?:recommend (?:a|an)|does anyone know|what is the best|look up|search the web)\b',narrative,re.I):
        status='HUMAN_REVIEW_REQUIRED';reasons=['POSSIBLE_EXTERNAL_KNOWLEDGE_DEPENDENCE']
    elif len(sentences)>=3 and constraints>=2:
        status='SUITABLE';reasons=['HEURISTIC_MULTIPLE_STATEMENTS_AND_CONSTRAINT_CUES']
    else:
        status='POSSIBLY_SUITABLE';reasons=['SEMANTIC_EVIDENCE_SUFFICIENCY_NOT_VALIDATED']
    return dict(suitability_status=status,suitability_reasons=reasons,suitability_method='deterministic_screen-v1',
                preliminary_narrative_complexity=dict(word_count=len(words),statement_segments=len(sentences),constraint_cues=constraints,
                    interpretation='Descriptive surface cues only; not question difficulty or semantic validation.'))


def question_proposal(question):
    q=(question or '').lower()
    rules=[('uncertainty_ambiguity',r'uncertain|cannot conclude|insufficient|ambiguous'),
           ('contradiction_detection',r'contradict|inconsistent'),('trade_off_reasoning',r'trade.off|competing priorit'),
           ('constraint_satisfaction',r'satisf(?:y|ies)|feasible|requirements|constraints'),
           ('comparative_reasoning',r'compare|cheaper|faster|difference'),('multi_step_inference',r'steps|sequence|combine.*facts'),
           ('causal_reasoning',r'why|caus(?:e|ed)|consequence'),('evidence_synthesis',r'synthesi|summarize.*evidence'),
           ('single_step_inference',r'infer|implies|conclude'),('direct_comprehension',r'what (?:color|time|date|name)|which (?:door|color)')]
    proposed=[label for label,pattern in rules if re.search(pattern,q)]
    primary=proposed[0] if proposed else 'unknown'
    level={'direct_comprehension':1,'single_step_inference':2,'comparative_reasoning':2,
           'multi_step_inference':3,'causal_reasoning':None,'constraint_satisfaction':3,'evidence_synthesis':3,
           'trade_off_reasoning':4,'contradiction_detection':None,'uncertainty_ambiguity':5}.get(primary)
    return dict(reasoning_type=primary,proposed_reasoning_type=primary,reviewed_reasoning_type=None,
        secondary_reasoning_types=proposed[1:],reasoning_validation_status='PROPOSED_UNREVIEWED' if proposed else 'UNKNOWN',
        reasoning_taxonomy_version=REASONING_VERSION,proposed_question_difficulty=level,reviewed_question_difficulty=None,
        difficulty=level,difficulty_validation_status='PROPOSED_UNREVIEWED' if level else 'UNKNOWN',
        difficulty_rubric_version=DIFFICULTY_VERSION,difficulty_annotation_rationale='Question-cue heuristic only; count actual inference steps and evidence during independent review.',
        labels_validated=False,human_review_required=True)
