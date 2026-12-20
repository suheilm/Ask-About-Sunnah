from types import SimpleNamespace
from unittest.mock import Mock
import pytest
import cloud
from query_router import Route, MESSAGES
from evaluate import cases, holdout
from search import lookup


@pytest.mark.parametrize('intent',list(MESSAGES))
def test_router_stops_before_search(intent):
    client,index=Mock(),Mock()
    client.responses.parse.return_value=SimpleNamespace(output_parsed=Route(intent=intent))
    stats,trace={},{}
    assert cloud.ask('A test question',connection=(client,index),stats=stats,trace=trace) is None
    assert trace['intent']==intent and not trace['ranked']
    assert stats['Message']==MESSAGES[intent]
    client.embeddings.create.assert_not_called()
    index.query.assert_not_called()


def test_punctuation_never_calls_model():
    client,index=Mock(),Mock()
    stats={}
    assert cloud.ask('???',connection=(client,index),stats=stats) is None
    assert stats['Intent']=='ambiguous'
    client.responses.parse.assert_not_called()


def test_new_prompts():
    fresh=list(holdout())
    questions={r[2] for r in fresh}
    assert len(questions)==18 and questions.isdisjoint({r[2] for r in cases()})
    ids={key for *_,groups in fresh for group in groups for key in group}
    assert len(lookup(ids))==len(ids)


def test_two_questions_and_repeated_punctuation():
    from query_router import classify
    run=Mock(return_value=Route(intent='clear'))
    assert classify('How do I give charity? What are the rules of travel?',run,'')=='multi_topic'
    run.assert_not_called()
    assert classify('Giving charity???',run,'')=='clear'


def test_ui_clarification_and_full_narration_first(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from search import lookup
    import tempfile
    from pathlib import Path
    import ingest
    record=lookup(['bukhari-1-1-1'])[0]
    def simulate(q, collection, stats):
        if q=='Is it allowed?':
            stats['Message']=MESSAGES['ambiguous']
            return None
        return cloud.Answer(record=record['id'],quote=record['text'][:40],summary='Sample summary'),record
    monkeypatch.setattr(cloud,'ask',simulate)
    monkeypatch.setattr(cloud,'ready',lambda:True)
    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setattr(ingest,'DATA',Path(d))
        (Path(d)/'published.json').touch()
        app=AppTest.from_file('app.py',default_timeout=20).run()
        assert not app.toggle and not app.checkbox
        app.text_area[0].set_value('Is it allowed?')
        next(b for b in app.button if b.label=='Ask').click().run()
        assert not app.exception and app.info[0].value==MESSAGES['ambiguous']
        next(b for b in app.button if b.label=='New question').click().run()
        next(b for b in app.button if 'intentions' in b.label).click().run()
        assert not app.exception and app.text[0].value==record['text']
        assert [t.value for t in app.text]==[record['text'],'Sample summary']
        assert [e.label for e in app.expander][:2]==['AI summary','Original PDF']
        assert not any(e.label=='Full narration' for e in app.expander)
        rendered=' '.join(e.proto.body for e in app.get('html'))
        assert 'Supporting passage' not in rendered
        assert rendered.index('Full narration') < rendered.index('Hadith reference') < rendered.index(record['reference'])
