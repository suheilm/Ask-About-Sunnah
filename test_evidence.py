import json
import pytest
from pydantic import ValidationError
from evidence_extractor import extract, numbered, Selection, spans
from ingest import DATA

TEXT = 'Dr. Ali b. Zayd said, “Feed the hungry, visit the sick.”  Then he left. Last part'
RECORD = {'id':'r', 'text':TEXT}


def choice(a=1,b=2,key='r',ok=True):
    return Selection(record=key,start_segment=a,end_segment=b,sufficient_evidence=ok)


def test_contiguous_quote():
    assert len(numbered(TEXT))==3
    r,q,a,b=extract(choice(),[RECORD])
    assert q == TEXT[a:b] == TEXT.split(' Last')[0]
    assert extract(choice(3,3),[RECORD])[1]=='Last part'
    with pytest.raises(ValidationError):
        choice(True,1)


@pytest.mark.parametrize('bad',[choice(0),choice(-1),choice(3,2),choice(2,4),choice(key='other'),choice(ok=False),None])
def test_invalid_range(bad):
    assert extract(bad,[RECORD]) is None


def test_corpus_spans():
    for line in (DATA/'hadith.jsonl').read_text().splitlines():
        text=json.loads(line)['text']
        offsets=list(spans(text))
        assert offsets[0][0]==0 and offsets[-1][-1]==len(text)
        assert all(a<b and text[a:b].strip() for a,b in offsets)
        assert all(end<=start and not text[end:start].strip()
                   for (_,end),(start,_) in zip(offsets, offsets[1:]))
