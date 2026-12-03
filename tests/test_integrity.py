"""Regression tests use mocked inference, never proof of model or network behavior."""
import pytest
from app import db, prospects, llm_client, pipeline
from app.workflows import engine

def test_context_changed_during_model_call_is_not_persisted(db_path,monkeypatch):
    conn=db.connect();product=db.create_product(conn,name='one',description='old');conn.commit();conn.close()
    def generate(*args,**kwargs):
        c=db.connect();c.execute('UPDATE products SET description=? WHERE id=?',('new',product));c.commit();c.close()
        return engine.Profile(supplied_facts=[],overview='old',products=[],target_market='',value_proposition='',assumptions=[],missing_information=[])
    monkeypatch.setattr(llm_client,'generate_json',generate)
    with pytest.raises(ValueError,match='changed during inference'): engine.execute('profile',product)
    conn=db.connect();assert conn.execute('SELECT COUNT(*) FROM business_profiles').fetchone()[0]==0;conn.close()

def test_pipeline_refuses_resume_after_context_change(db_path):
    conn=db.connect();pid=db.create_product(conn,name='one');prospect=db.create_prospect(conn,product_id=pid,company_name='x');conn.commit()
    run,_=pipeline.enqueue(conn,pid,prospect)
    conn.execute('UPDATE products SET description=? WHERE id=?',('changed',pid));conn.commit();conn.close()
    with pytest.raises(ValueError,match='inputs changed'): pipeline.handle({'run_id':run,'product_id':pid,'prospect_id':prospect})

def test_optout_during_generation_prevents_draft_commit(db_path,monkeypatch,tmp_path):
    monkeypatch.setattr(prospects,'DEFAULT_PAGE_DIR',tmp_path)
    conn=db.connect();pid=db.create_product(conn,name='one');prospect=db.create_prospect(conn,product_id=pid,company_name='x');conn.commit()
    conn.execute('INSERT INTO icps(product_id,icp_json,created_at) VALUES(?,?,?)',(pid,'{}',db.utcnow()));conn.commit()
    prospects.store_prospect_page(conn,prospect_id=prospect,text='A synthetic company is hiring engineers.');conn.close()
    def generate(*a,**k):
        c=db.connect();c.execute('UPDATE prospects SET do_not_contact=1 WHERE id=?',(prospect,));c.commit();c.close()
        return engine.Email(subject='hello',body='hello',rationale='',evidence=[])
    monkeypatch.setattr(llm_client,'generate_json',generate)
    with pytest.raises(ValueError,match='do not contact'): engine.execute('email',pid,prospect)
    conn=db.connect();assert conn.execute('SELECT COUNT(*) FROM emails').fetchone()[0]==0;conn.close()

def test_changed_page_during_inference_is_not_persisted(db_path,monkeypatch,tmp_path):
    monkeypatch.setattr(prospects,'DEFAULT_PAGE_DIR',tmp_path)
    c=db.connect();pid=db.create_product(c,name='one');person=db.create_prospect(c,product_id=pid,company_name='x');c.commit()
    c.execute('INSERT INTO icps(product_id,icp_json,created_at) VALUES(?,?,?)',(pid,'{}',db.utcnow()));c.commit()
    prospects.store_prospect_page(c,prospect_id=person,text='Company is hiring engineers.');c.close()
    def generate(*a,**k):
        c=db.connect();prospects.store_prospect_page(c,prospect_id=person,text='A totally different page.');c.close()
        return engine.Research(observed_facts=[],summary='old',interpretation='',missing_information=[])
    monkeypatch.setattr(llm_client,'generate_json',generate)
    with pytest.raises(ValueError,match='source changed'):engine.execute('research',pid,person)
    c=db.connect();assert c.execute('SELECT COUNT(*) FROM prospect_research').fetchone()[0]==0;c.close()

def test_api_queue_pipeline_persists_outputs(db_path,monkeypatch,tmp_path):
    from fastapi.testclient import TestClient
    from app import batch
    from app.main import app
    from app.queue_worker import QueueWorker
    monkeypatch.setattr(prospects,'DEFAULT_PAGE_DIR',tmp_path)
    monkeypatch.setattr(llm_client,'require_installed',lambda: {'name':'test-only'})
    monkeypatch.setattr('app.queue_worker.ollama_up',lambda:True)
    monkeypatch.setattr(batch,'embed_texts',lambda texts,**kwargs:[[1.0,0.0] for _ in texts])
    def generate(prompt,schema,**kwargs):
        if schema is engine.Profile: return engine.Profile(supplied_facts=[],overview='profile',products=[],target_market='',value_proposition='',assumptions=[],missing_information=[])
        if schema is engine.ICP: return engine.ICP(industries=[],buyer_titles=['Director'],pain_points=[],buying_triggers=[],qualification_criteria=[],disqualification_criteria=[],constraints=[],value_proposition='')
        if schema is engine.Research: return engine.Research(observed_facts=[],summary='summary',interpretation='',missing_information=[])
        if schema is engine.Signals: return engine.Signals(signals=[engine.Signal(type='hiring',evidence='hiring engineers',confidence=.8,relevance='relevant')])
        if schema is engine.Problem: return engine.Problem(observed_facts=[],inferred_problem='possible',evidence=['hiring engineers'],product_relevance='',missing_information=[])
        if schema is engine.Email: return engine.Email(subject='Hello',body='Draft',rationale='source',evidence=['hiring engineers'])
        raise AssertionError(schema)
    monkeypatch.setattr(llm_client,'generate_json',generate)
    batch.register_batch_handlers();engine.register();pipeline.register()
    conn=db.connect();pid=db.create_product(conn,name='one');person=db.create_prospect(conn,product_id=pid,company_name='x');conn.commit();prospects.store_prospect_page(conn,prospect_id=person,text='Company is hiring engineers.');conn.close()
    response=TestClient(app).post(f'/api/products/{pid}/pipeline/{person}')
    assert response.status_code==202
    assert QueueWorker().run_once()==1
    conn=db.connect();task=db.get_task(conn,response.json()['task_id'])
    assert task['status']=='done',task['last_error']
    assert conn.execute('SELECT count(*) FROM emails WHERE prospect_id=?',(person,)).fetchone()[0]==1
    assert conn.execute('SELECT count(*) FROM pipeline_steps WHERE run_id=? AND status=\'done\'',(response.json()['run_id'],)).fetchone()[0]==7
    conn.close()
