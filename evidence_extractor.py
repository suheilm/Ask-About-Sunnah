"""One-based contiguous segment IDs over normalized parent text. No model-written quotes."""
import re
from pydantic import BaseModel, StrictInt


class Selection(BaseModel):
    record: str
    start_segment: StrictInt
    end_segment: StrictInt
    sufficient_evidence: bool


# Boundaries are hints, not a rewrite. Keep trailing quotation marks in the source.
BOUNDARY = re.compile(r'''[.!?]+["’”')\]]*(?=\s+|$)''')
ABBREV = re.compile(r'(?:\b(?:mr|mrs|dr|vol|no|b|i\.e|e\.g|etc)|\b[A-Z])\.$', re.I)


def spans(text):
    start = 0
    for m in BOUNDARY.finditer(text):
        if m.group() == '.' and ABBREV.search(text[max(0,m.end()-10):m.end()]):
            continue
        yield start, m.end()
        start = m.end()
        while start < len(text) and text[start].isspace():
            start += 1
    if start < len(text):
        yield start, len(text)


def numbered(text):
    return {str(i):text[a:b] for i,(a,b) in enumerate(spans(text),1)}


def extract(choice, records):
    if not choice or not choice.sufficient_evidence:
        return None
    r = next((r for r in records if r['id']==choice.record),None)
    if not r:
        return None
    offsets = list(spans(r['text']))
    first,last = choice.start_segment,choice.end_segment
    if not 1 <= first <= last <= len(offsets):
        return None
    start,end = offsets[first-1][0],offsets[last-1][1]
    quote = r['text'][start:end]
    return (r,quote,start,end) if quote.strip() else None
