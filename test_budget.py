import pytest
import cloud
import config as cfg
from context_manager import BudgetError, count, prepare, select, serialize, validate_question


def test_limits_before_services(monkeypatch):
    monkeypatch.setattr(cloud, 'clients', lambda: pytest.fail('unexpected network request'))
    q = 'word ' * cfg.MAX_QUERY_TOKENS
    assert validate_question(q, cloud.MODEL) == q.strip()
    for invalid in (' ', q + 'more'):
        with pytest.raises(BudgetError):
            cloud.ask(invalid)


def test_complete_ranked_prefix(monkeypatch):
    first = dict(id='source-1', text='quote "one" ' * 30)
    second = dict(id='source-2', text='example ' * 100)
    limit = count(serialize({first['id']: first['text']}), cloud.MODEL)
    monkeypatch.setattr(cfg, 'MAX_RETRIEVAL_TOKENS', limit)
    args = ('question', cloud.MODEL, cloud.Answer, 'instructions')
    assert select([first, first, second], *args) == [first]
    monkeypatch.setattr(cfg, 'MAX_RETRIEVAL_TOKENS', limit-1)
    with pytest.raises(BudgetError):
        select([first], *args)


@pytest.mark.parametrize('schema', [cloud.Answer, cloud.Check])
def test_framing_and_reserves(monkeypatch, schema):
    args = (cloud.MODEL, schema, 'instructions', {'question': 'Why?', 'source': 'a' * 500})
    body, tokens = prepare(*args)
    assert tokens > count(body, cloud.MODEL)
    cap = tokens + cfg.MAX_OUTPUT_TOKENS + cfg.CONTEXT_SAFETY_BUFFER
    monkeypatch.setattr(cfg, 'REQUEST_BUDGET', cap)
    assert prepare(*args)[1] == tokens
    monkeypatch.setattr(cfg, 'REQUEST_BUDGET', cap - 1)
    with pytest.raises(BudgetError):
        prepare(*args)
