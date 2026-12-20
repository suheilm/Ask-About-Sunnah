import json
from unittest.mock import Mock
from types import SimpleNamespace as NS
from streamlit.testing.v1 import AppTest
import cloud
from ingest import DATA, RAW, pymupdf
from search import local,lookup

def test_corpus():
    rows=list(map(json.loads,(DATA/'hadith.jsonl').read_text().splitlines()))
    assert len(rows)==len({r['id'] for r in rows})==13911
    assert all(r['text'] and 'AHIH' not in r['text'] for r in rows)
    assert all(r['needs_review'] for r in rows if '???' in r['text'])
    assert any(r['page_end']>r['page_start'] for r in rows)
    assert lookup(['muslim-0-029-5635','muslim-0-030-5864'])[1]['page_start']==1443

def test_sources():
    for key,page in [('bukhari-1-1-1',7),('muslim-0-001-0162',101)]:
        r=lookup([key])[0]
        assert r['page_start']==page
        with pymupdf.open(RAW/r['file']) as pdf:
            assert r['reference'] in pdf[page-1].get_text()
            assert r['raw_text'].splitlines()[0] in pdf[page-1].get_text()

def test_search():
    assert 'bukhari-1-1-1' in [r['id'] for r in local('What role do intentions play in deeds?')]
    assert local('kindness to parents','muslim')[0]['collection']=='muslim'
    for q in ['which prayer reminder app should I install?', 'bitcoin trading', 'is it?', ' "" ']:
        assert not local(q)

def test_ai(monkeypatch,tmp_path):
    import hashlib
    monkeypatch.setattr(cloud,'DATA',tmp_path)
    (tmp_path/'hadith.jsonl').write_bytes(b'test')
    (tmp_path/'published.json').write_text(json.dumps(dict(index=cloud.INDEX,namespace=cloud.NS,
        version=hashlib.sha256(b'test').hexdigest())))
    client,index=Mock(),Mock()
    monkeypatch.setattr(cloud,'clients',lambda:(client,index))
    r=lookup(['bukhari-1-1-1'])[0]
    index.query.return_value=NS(matches=[NS(metadata={'record':r['id']})])
    client.embeddings.create.return_value=NS(data=[NS(embedding=[0.1])])
    a=cloud.Answer(summary='Intentions matter.',record=r['id'],quote='The reward of deeds depends upon the intentions')
    selection=cloud.Selection(record=r['id'],start_segment=1,end_segment=1,sufficient_evidence=True)
    for ok in [True,False]:
        client.responses.parse.side_effect=[NS(output_parsed=NS(intent="clear")),NS(output_parsed=selection),NS(output_parsed=cloud.Summary(summary=a.summary)),NS(output_parsed=cloud.Check(directly_supported=ok))]
        stats = {}
        assert bool(cloud.ask('intentions', stats=stats))==ok
        assert stats['Included narrations']==1
        assert json.loads(client.responses.parse.call_args_list[-2].kwargs['input']) == {'quote':cloud.numbered(r['text'])['1']}
        assert stats['Check estimated input tokens'] > 0
        for call in client.responses.parse.call_args_list:
            assert call.kwargs['max_output_tokens']==cloud.cfg.MAX_OUTPUT_TOKENS
            assert call.kwargs['truncation']=='disabled'
    a.quote='An entirely fabricated passage.'
    assert not cloud.validate(a,[r])
    a.quote=r['text']
    a.record='fake'
    assert not cloud.validate(a,[r])

def test_ui(monkeypatch):
    monkeypatch.setattr(cloud,"ready",lambda:False)
    app=AppTest.from_file('app.py',default_timeout=25).run()
    app.button[1].click().run()
    assert not app.exception and app.expander
    app.text_area[0].set_value('bitcoin trading')
    next(b for b in app.button if b.label=="Search").click().run()
    assert not app.exception and app.info and not app.expander


def test_upload_resume(monkeypatch,tmp_path):
    monkeypatch.setattr(cloud,'DATA',tmp_path)
    client,index=Mock(),Mock()
    monkeypatch.setattr(cloud,'ready',lambda:True)
    monkeypatch.setattr(cloud,'clients',lambda create:(client,index))
    r=lookup(['bukhari-1-1-1'])[0]
    skipped=dict(r,id='withheld',needs_review=True)
    (tmp_path/'hadith.jsonl').write_text(json.dumps(r)+'\n'+json.dumps(skipped)+'\n')
    client.embeddings.create.return_value=NS(data=[NS(embedding=[0.1])])
    cloud.upload()
    cloud.upload()
    client.embeddings.create.assert_called_once()
    index.upsert.assert_called_once()
    vector=index.upsert.call_args.kwargs['vectors'][0]
    assert vector['metadata']['record']==r['id']
    assert 'text' not in vector['metadata']


def test_quote_boundaries():
    source = dict(id="example", text='He said, "The first sentence is here. Then he continued."')
    a = cloud.Answer(summary="Example", record="example", quote='He said, "The first sentence is here."')
    assert cloud.validate(a, [source]) == source
    assert a.quote in source["text"]
    a.quote = 'He said, "The first sentence was here."'
    assert cloud.validate(a, [source]) is None
