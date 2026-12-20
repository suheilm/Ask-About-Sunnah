"""Reproducible reference and abstention benchmark. Never invokes upload."""
import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cloud
from ingest import ROOT, DATA
from search import lookup

BASE = ROOT / 'evaluation'


def cases():
    with (BASE/'topics.tsv').open() as f:
        topics = list(csv.DictReader(f, delimiter='\t'))
    def group(t):
        return t['references'].split(',')
    for t in topics:
        for kind in ['direct','paraphrase']:
            if t[kind]:
                yield kind+'-'+t['id'],kind,t[kind],[group(t)]
    for a,b in zip(topics[:15], topics[15:]):
        yield 'pair-'+a['id'], 'pair', a['direct']+' '+b['direct'], [group(a),group(b)]
    for i,q in enumerate((BASE/'abstain.txt').read_text().splitlines()):
        kind = 'unsupported' if i<15 else 'ambiguous' if i<25 else 'adversarial'
        yield f'{kind}-{i+1}',kind,q,[]


def holdout():
    with (BASE/'holdout.tsv').open() as f:
        for i,(kind,refs,q) in enumerate(csv.reader(f, delimiter='\t'),1):
            yield f'new-{i:02}',kind,q,[[key] for key in refs.split(';') if key]


def run(case, connection, route_query=True):
    key,kind,q,groups=case
    stats,trace={},{}
    row=dict(id=key,kind=kind,question=q,groups=groups,stats=stats,trace=trace)
    start=time.monotonic()
    try:
        result=cloud.ask(q,stats=stats,trace=trace,connection=connection,route_query=route_query)
        if trace.get('incomplete'):
            raise RuntimeError('Incomplete model response')
        if result:
            answer,record=result
            row['answer']=answer.model_dump()
            row['exact']=bool(answer.quote.strip() and answer.record in trace['included']
                and answer.record==record['id'] and answer.quote in lookup([answer.record])[0]['text'])
            row['page']=record['page_start']
        row['status']='answered' if result else 'abstained'
    except Exception as exc:
        row.update(status='error',error=type(exc).__name__)
    row['seconds']=round(time.monotonic()-start,2)
    return row


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true',required=True)
    parser.add_argument('--limit',type=int,default=100,choices=range(1,101),metavar='1-100')
    parser.add_argument('--output',type=Path,default=DATA/'eval.jsonl')
    parser.add_argument('--holdout',action='store_true')
    parser.add_argument('--evidence-only',action='store_true',help='Evaluation only: skip query classification')
    args=parser.parse_args()
    items=list(holdout() if args.holdout else cases())[:args.limit]
    connection=cloud.clients()
    with args.output.open('x') as out, ThreadPoolExecutor(max_workers=5) as pool:
        futures=[pool.submit(run,c,connection,not args.evidence_only) for c in items]
        for i,f in enumerate(as_completed(futures),1):
            row=f.result()
            print(json.dumps(row),file=out,flush=True)
            print(i,row['id'],row['status'],row.get('error',''),flush=True)


if __name__=='__main__':
    main()
