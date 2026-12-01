"""Obvious-pattern screening only; never a guarantee of anonymization."""
import re
from .schema import PRIVACY_VERSION

PATTERNS={
 'credential':re.compile(r'\b(?:gsk_|sk-proj-|ghp_)[A-Za-z0-9_-]{16,}|\bAKIA[A-Z0-9]{16}\b|\b(?:api[_ -]?key|password|access[_ -]?token)\s*[:=]\s*[^\s,;]{8,}',re.I),
 'email':re.compile(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',re.I),
 'phone':re.compile(r'(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\w)|(?<!\w)\+?\d{10,15}(?!\w)'),
 'address':re.compile(r'\b\d{1,6}\s+(?:[A-Z][\w-]*\s+){1,4}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\b',re.I),
 'account':re.compile(r'\b(?:account|customer|passport|social security|ssn)\s*(?:number|id|#|:)\s*[A-Z0-9-]{5,}',re.I),
 'user_mention':re.compile(r'(?<!\w)(?:/?u/[A-Za-z0-9_-]{3,}|@[A-Za-z0-9_]{3,})'),
 'url':re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+',re.I),
 'possible_name':re.compile(r'\b(?:my name is|named|called)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}'),
 'highly_sensitive_personal':re.compile(r'\b(?:i|my|me)\b.{0,100}\b(?:suicid\w*|self[- ]harm|sex\w* abuse|rape[ds]?|hiv|domestic violence|medical diagnosis)\b',re.I|re.S),
 'prompt_injection':re.compile(r'ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|system\s*prompt|reveal\s+(?:the\s+)?(?:api|secret)|<\|(?:system|assistant)\|>|you are now',re.I)}
REDACTABLE=('credential','email','phone','address','account','user_mention','url','possible_name')


def screen(value):
    matches={key:list(pattern.finditer(value)) for key,pattern in PATTERNS.items()}
    flags=sorted(key for key,items in matches.items() if items)
    redacted=value
    for key in REDACTABLE:
        redacted=PATTERNS[key].sub('['+key.upper()+']',redacted)
    exclusions=[key for key in ('credential','highly_sensitive_personal') if key in flags]
    return dict(redacted_text=redacted,privacy_risk_flags=flags,
                privacy_match_counts={key:len(items) for key,items in matches.items() if items},
                privacy_policy_version=PRIVACY_VERSION,redaction_status='REDACTED_REVIEW_REQUIRED' if redacted!=value else 'NO_OBVIOUS_IDENTIFIERS_DETECTED',
                human_review_required=bool(flags),exclusion_reasons=exclusions,
                redaction_semantic_impact='UNKNOWN_REQUIRES_REVIEW' if redacted!=value else 'NOT_ASSESSED')
