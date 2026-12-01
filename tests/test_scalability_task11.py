"""Synthetic pagination correctness and schema-v1 upgrade only."""
import pytest
from benchmarks.task11.workloads import create_fixture
from Scripts.common import ROOT

@pytest.fixture
def projection(tmp_path):
    # Store's existing privacy contract requires operational scratch under ROOT.
    from Scripts.identity import fingerprint
    path=ROOT/'.local-tmp/task11/tests'/fingerprint(str(tmp_path))/'projection.sqlite3'
    return create_fixture(path,400)[:2]

@pytest.mark.parametrize('offset,lower,upper,candidate,judge',[(0,0,1,None,None),(300,0,1,None,None),(10,.1,.4,None,None),(50,0,1,'SIM_CANDIDATE_0',None),(20,0,1,None,'SIM_JUDGE_1')])
def test_index_page_matches_original_order_and_filters(projection,offset,lower,upper,candidate,judge):
    import json
    store,ident=projection;where='experiment_id=? AND absolute_disagreement BETWEEN ? AND ?';params=[ident,lower,upper]
    if candidate:where+=' AND candidate_model=?';params.append(candidate)
    if judge:where+=' AND judge_model=?';params.append(judge)
    with store.connection() as con:
        expected=[json.loads(r[0]) for r in con.execute(f'SELECT payload FROM evaluations WHERE {where} ORDER BY case_id,candidate_model,judge_model,judge_fingerprint LIMIT ? OFFSET ?',params+[25,offset])]
        total=con.execute(f'SELECT count(*) FROM evaluations WHERE {where}',params).fetchone()[0]
    actual=store.evaluations(ident,offset,25,candidate,judge,lower=lower,upper=upper)
    assert actual['items']==expected and actual['total']==total

def test_covering_index_installs_on_existing_schema_one(projection):
    from backend.sqlite_store import Store
    store,ident=projection
    before=store.evaluations(ident,300,100)
    with store.connection() as con:con.execute('DROP INDEX evaluations_page')
    reopened=Store(store.path)
    assert reopened.evaluations(ident,300,100)==before
    assert reopened.integrity()['integrity_check']=='ok'
