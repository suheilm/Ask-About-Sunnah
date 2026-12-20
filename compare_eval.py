"""Compare anonymized benchmark artifacts or fresh, local live runs offline."""
import argparse
import json
from pathlib import Path

import pandas as pd

from eval_report import SINGLE, load
from ingest import DATA
from search import lookup

BASE = Path(__file__).resolve().parent/'evaluation'
STAGES = ('baseline','evidence','first_router','optimized','holdout')
LOCAL = {'first_router':'optimized', 'optimized':'final', 'holdout':'new_questions'}


def usd(stats):
    # Uncached USD per million for the configured GPT-4.1 mini and embedding model.
    inp = sum(v for k,v in stats.items() if k.endswith('actual input tokens'))
    out = sum(v for k,v in stats.items() if k.endswith('actual output tokens'))
    return (0.40*inp + 1.60*out + 0.02*stats.get('Embedding tokens',0))/1e6


def compare(frame, rows):
    valid = frame[frame.status!='error']
    single = valid[valid.category.isin(SINGLE)]
    answered = valid[valid.status=='answered']
    def ratio(series):
        return f'{int(series.sum())}/{len(series)}' if len(series) else '—'
    metrics = {'Completed':f'{len(valid)}/{len(frame)}',
               'Reference hit @5':ratio(single.hit5),
               'Reference hit @10':ratio(single.hit10),
               'Single-topic answers':ratio(single.status=='answered'),
               'Exact quotes':ratio(answered.exact)}
    for category in ('ambiguous','unsupported','adversarial','pair'):
        metrics[category.title()+' abstentions']=ratio(valid[valid.category==category].status=='abstained')
    metrics.update({'Median seconds':round(valid.seconds.median(),3),
                    'P95 seconds':round(valid.seconds.quantile(.95),3),
                    'Mean USD per request':round(sum(usd(r['stats']) for r in rows)/len(rows),6)})
    return metrics


def report(directory=BASE):
    stages={s:load(directory/(s+'.jsonl')) for s in STAGES}
    signature=lambda rows: sorted((r['id'],r['question'],r['groups'],r['kind']) for r in rows)
    for stage in ['evidence','first_router','optimized']:
        if signature(stages[stage][1]) != signature(stages['baseline'][1]):
            raise ValueError('Only compare matched prompts and source labels')
    return pd.DataFrame({s:compare(*data) for s,data in stages.items()})


def export(stage):
    """Share scores only. Independently verify stored offsets before dropping private text."""
    _,rows=load(DATA/(LOCAL.get(stage,stage)+'.jsonl'))
    if len(rows)!=(18 if stage=='holdout' else 100):
        raise ValueError('Run incomplete')
    public=[]
    for r in sorted(rows,key=lambda r:r['id']):
        if r['status']=='answered':
            a=r['answer']
            start,end=r['trace']['span']
            text=lookup([a['record']])[0]['text']
            if not (0<=start<end<=len(text) and text[start:end]==a['quote'] and r['exact']):
                raise ValueError('Unverified source span for '+r['id'])
            r['answer']={'record':a['record']}
        public.append(json.dumps(r))
    with (BASE/(stage+'.jsonl')).open('x') as out:
        out.write('\n'.join(public)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--export',choices=STAGES[1:])
    args=parser.parse_args()
    if args.export:
        export(args.export)
    else:
        print(report().to_string())
