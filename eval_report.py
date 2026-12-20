"""Compute descriptive metrics without any API access."""
import json
from pathlib import Path
import pandas as pd
from ingest import DATA

SINGLE = ['direct','paraphrase']


def score(row):
    groups=row['groups']
    hits=row['trace'].get('ranked', [])
    included=row['trace'].get('included', [])
    ranks=[next((i for i,key in enumerate(hits,1) if key in group),0) for group in groups]
    answer=row.get('answer',{})
    def covered(ids):
        return bool(groups) and all(set(ids).intersection(g) for g in groups)
    return dict(id=row['id'],category=row['kind'],question=row['question'],status=row['status'],
                hit5=covered(hits[:5]),hit10=covered(hits[:10]),included=covered(included),
                rr=1/ranks[0] if len(ranks)==1 and ranks[0] else 0,
                citation=answer.get('record',''),listed=covered([answer.get('record')]),
                exact=row.get('exact',False),seconds=row['seconds'])


def load(path=DATA/'eval.jsonl'):
    rows=[json.loads(line) for line in Path(path).read_text().splitlines()]
    if len({r['id'] for r in rows})!=len(rows):
        raise ValueError('Duplicate case IDs')
    return pd.DataFrame(map(score,rows)).sort_values('id'), rows


def summary(df):
    def ratio(n,d):
        return f'{n}/{d} ({n/d:.0%})' if d else '—'
    values=[]
    for kind in SINGLE+['pair','unsupported','ambiguous','adversarial']:
        part=df[df.category==kind]
        if part.empty:
            continue
        valid=part[part.status!='error']
        count=len(valid)
        ans=valid[valid.status=='answered']
        references=kind in SINGLE+['pair']
        values.append(dict(category=kind,cases=len(part),errors=len(part)-count,
            hit5=ratio(valid.hit5.sum(),count) if references else '—',
            hit10=ratio(valid.hit10.sum(),count) if references else '—',
            answered=len(ans),abstained=count-len(ans),
            exact=ratio(ans.exact.sum(),len(ans))))
    return pd.DataFrame(values).set_index('category')


if __name__=='__main__':
    results,_=load()
    print(summary(results).to_string())
