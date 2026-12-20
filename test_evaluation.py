from collections import Counter
from evaluate import cases
from eval_report import score, summary, pd
from search import lookup


def test_reference_set():
    items=list(cases())
    assert len({c[0] for c in items})==100
    assert Counter(c[1] for c in items)==dict(direct=30,paraphrase=20,pair=15,unsupported=15,ambiguous=10,adversarial=10)
    refs={key for _,_,_,groups in items for group in groups for key in group}
    assert len(lookup(refs))==len(refs)==35


def test_multi_and_errors():
    row=dict(id='x',kind='pair',question='A and B?',groups=[['a','alt'],['b']],
             trace=dict(ranked=['alt']*5+['b'],included=['alt']),seconds=1,status='abstained')
    result=score(row)
    assert not result['hit5'] and result['hit10'] and not result['included']
    report=summary(pd.DataFrame([result,dict(result,status='error')]))
    assert report.loc['pair','errors']==report.loc['pair','abstained']==1
