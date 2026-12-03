"""Workflow integration using test-only model outputs, never proof of inference."""
import json
import pytest
from app import db, llm_client, prospects
from app.workflows import engine

def setup_data(db_path, monkeypatch, tmp_path):
    monkeypatch.setattr(prospects, 'DEFAULT_PAGE_DIR', tmp_path, raising=False)
    conn = db.connect()
    p = db.create_product(conn, name='Widget', description='Inventory tools for retailers')
    q = db.create_product(conn, name='Other', description='Recruiting services')
    conn.commit()
    prospects.import_prospects_csv(conn, product_id=p, csv_text='company_name,contact_title\nExample,VP Sales\n')
    row = db.list_prospects(conn, p)[0]
    conn.execute('INSERT INTO icps(product_id,icp_json,created_at) VALUES(?,?,?)',(p,json.dumps({'buyer_titles':['VP Sales']}),db.utcnow()))
    conn.commit(); conn.close()
    return p,q,row['id']

def test_product_isolation_before_inference(db_path, monkeypatch, tmp_path):
    p,q,prospect = setup_data(db_path, monkeypatch, tmp_path)
    monkeypatch.setattr(llm_client,'generate_json',lambda *a,**k: pytest.fail('unexpected model call'))
    with pytest.raises(ValueError, match='for product'):
        engine.execute('reply', q, prospect, 'hello')

def test_signals_drop_unverified_and_preserve_on_failure(db_path, monkeypatch, tmp_path):
    p,q,prospect = setup_data(db_path, monkeypatch, tmp_path)
    monkeypatch.setattr(prospects,'load_prospect_page',lambda *a,**k: 'Example is hiring new engineers in Singapore.')
    conn=db.connect(); conn.execute("UPDATE prospects SET page_text_path='sample.txt' WHERE id=?",(prospect,)); conn.commit(); conn.close()
    monkeypatch.setattr(llm_client,'generate_json',lambda *a,**k: engine.Signals(signals=[engine.Signal(type='hiring',evidence='hiring new engineers', confidence=.8,relevance='growth'),engine.Signal(type='funding',evidence='raised 20 million',confidence=.9,relevance='growth')]))
    result = engine.execute('signals',p,prospect)
    assert len(result['signals']) == 1 and result['dropped_unverified'] == 1
    monkeypatch.setattr(llm_client,'generate_json',lambda *a,**k: (_ for _ in ()).throw(RuntimeError('failure')))
    with pytest.raises(RuntimeError): engine.execute('signals',p,prospect)
    conn=db.connect(); assert conn.execute('SELECT COUNT(*) FROM signals').fetchone()[0] == 1; conn.close()

def test_unsubscribe_blocks_email(db_path, monkeypatch, tmp_path):
    p,q,prospect = setup_data(db_path, monkeypatch, tmp_path)
    monkeypatch.setattr(llm_client,'generate_json',lambda *a,**k: engine.Reply(label='uncertain',evidence_excerpt='remove me',reasoning='request',confidence=.5,next_action='review'))
    result=engine.execute('reply',p,prospect,'Please remove me from your list')
    assert result['label']=='unsubscribe'
    with pytest.raises(ValueError,match='do not contact'): engine.execute('email',p,prospect)

def test_cloud_model_name_rejected():
    with pytest.raises(ValueError): llm_client._resolve_model('qwen3:cloud')
    with pytest.raises(ValueError): llm_client._resolve_model('https://example.com/model')

def test_pipeline_deduplicates_and_resumes_completed_steps(db_path, monkeypatch, tmp_path):
    from app import pipeline
    p,q,prospect = setup_data(db_path, monkeypatch, tmp_path)
    conn = db.connect(); run,task = pipeline.enqueue(conn,p,prospect)
    assert pipeline.enqueue(conn,p,prospect) == (run,task)
    conn.close(); calls=[]
    def execute(stage,*args):
        calls.append(stage)
        if stage == 'signals' and calls.count('signals') == 1: raise RuntimeError('temporary')
    monkeypatch.setattr(pipeline.engine,'execute',execute)
    monkeypatch.setattr(pipeline.batch,'embed_and_score_prospect',lambda *a: calls.append('score'))
    payload={'run_id':run,'product_id':p,'prospect_id':prospect}
    with pytest.raises(RuntimeError): pipeline.handle(payload)
    pipeline.handle(payload)
    assert calls.count('profile') == 1 and calls.count('signals') == 2
    conn=db.connect(); assert conn.execute('SELECT status FROM pipeline_runs WHERE id=?',(run,)).fetchone()[0]=='done';conn.close()

def test_embedding_load_is_local_only(monkeypatch):
    import sys, types
    from app import embeddings
    seen = {}
    def stub(name, **kwargs):
        seen.update(name=name, **kwargs)
        return object()
    monkeypatch.setitem(sys.modules, 'sentence_transformers', types.SimpleNamespace(SentenceTransformer=stub))
    embeddings._load_model('model')
    assert seen == {'name':'model','local_files_only':True}

def test_api_queue_workflow_is_scoped(db_path):
    import asyncio, httpx
    from app.main import app
    conn=db.connect(); a=db.create_product(conn,name='A'); b=db.create_product(conn,name='B'); conn.commit()
    prospects.import_prospects_csv(conn,product_id=a,csv_text='company_name\nExample\n')
    prospect=db.list_prospects(conn,a)[0]['id']; conn.close()
    async def call():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            invalid=await client.post('/api/workflows/research',json={'product_id':b,'prospect_id':prospect})
            valid=await client.post('/api/workflows/research',json={'product_id':a,'prospect_id':prospect})
            return invalid,valid
    invalid,valid=asyncio.run(call())
    assert invalid.status_code==404 and valid.status_code==202
    conn=db.connect(); assert conn.execute('SELECT status FROM task_queue WHERE id=?',(valid.json()['task_id'],)).fetchone()[0]=='queued';conn.close()

def test_history_reasoning_and_insufficient_evidence(db_path, monkeypatch, tmp_path):
    p,q,prospect = setup_data(db_path, monkeypatch, tmp_path)
    conn=db.connect(); conn.execute("UPDATE prospects SET page_text_path='sample.txt' WHERE id=?", (prospect,));conn.commit();conn.close()
    monkeypatch.setattr(prospects,'load_prospect_page',lambda *a,**k: 'The company is hiring engineers in Singapore.')
    def generate(prompt,schema,**kwargs):
        if schema is engine.Signals: return engine.Signals(signals=[engine.Signal(type='hiring',evidence='hiring engineers',confidence=.7,relevance='growth')])
        if schema is engine.Problem: return engine.Problem(observed_facts=[],inferred_problem='possible strain',evidence=['invented quotation'],product_relevance='maybe',missing_information=[])
        if schema is engine.Reply: return engine.Reply(label='interested',evidence_excerpt='please send details',reasoning='asked for details',confidence=.8,next_action='review')
        raise AssertionError(schema)
    monkeypatch.setattr(llm_client,'generate_json',generate)
    engine.execute('signals',p,prospect);engine.execute('signals',p,prospect)
    problem=engine.execute('problem',p,prospect)
    engine.execute('reply',p,prospect,'Please send details about this.')
    conn=db.connect()
    assert conn.execute('SELECT count(*) FROM signals WHERE prospect_id=?',(prospect,)).fetchone()[0]==2
    assert conn.execute('SELECT count(*) FROM signals WHERE prospect_id=? AND active=1',(prospect,)).fetchone()[0]==1
    assert problem['evidence_status']=='insufficient_evidence'
    row=conn.execute('SELECT reasoning,evidence_excerpt FROM replies WHERE prospect_id=?',(prospect,)).fetchone()
    assert row['reasoning']=='asked for details' and row['evidence_excerpt']=='please send details'
    conn.close()

def test_cross_product_email_suppression(db_path, monkeypatch, tmp_path):
    p,q,prospect=setup_data(db_path,monkeypatch,tmp_path)
    conn=db.connect();conn.execute("UPDATE prospects SET contact_email='user@example.test' WHERE id=?",(prospect,))
    other=db.create_prospect(conn,product_id=q,company_name='Other copy',contact_email='USER@example.test');conn.commit();conn.close()
    monkeypatch.setattr(llm_client,'generate_json',lambda *a,**k: engine.Reply(label='unsubscribe',evidence_excerpt='remove me',reasoning='opt-out',confidence=.9,next_action='stop'))
    engine.execute('reply',p,prospect,'Please remove me from your list')
    with pytest.raises(ValueError,match='do not contact'): engine.execute('email',q,other)

def test_installed_model_validation(monkeypatch):
    monkeypatch.setattr(llm_client,'installed_models',lambda:[{'name':'qwen3:4b','digest':'sha256:123'}])
    assert llm_client.require_installed('qwen3:4b')['digest']=='sha256:123'
    with pytest.raises(llm_client.ModelNotPulled): llm_client.require_installed('qwen3:8b')
    with pytest.raises(ValueError): llm_client.require_installed('qwen3:cloud')

def test_pipeline_reuses_current_context(db_path, monkeypatch, tmp_path):
    import hashlib
    from app import pipeline
    p,q,prospect=setup_data(db_path,monkeypatch,tmp_path)
    conn=db.connect(); prod=db.get_product(conn,p)
    digest=hashlib.sha256((prod['name']+'\0'+prod['description']+'\0'+prod['company_info']).encode()).hexdigest()
    conn.execute('INSERT INTO business_profiles(product_id,profile_json,created_at,context_hash) VALUES(?,?,?,?)',(p,'{}',db.utcnow(),digest))
    conn.execute('UPDATE icps SET context_hash=? WHERE product_id=?',(digest,p));conn.commit()
    run,_=pipeline.enqueue(conn,p,prospect);conn.close()
    calls=[];monkeypatch.setattr(pipeline.engine,'execute',lambda stage,*args:calls.append(stage))
    monkeypatch.setattr(pipeline.batch,'embed_and_score_prospect',lambda *args:None)
    pipeline.handle({'run_id':run,'product_id':p,'prospect_id':prospect})
    assert 'profile' not in calls and 'icp' not in calls and 'research' in calls

def test_draft_edit_keeps_original(db_path, monkeypatch, tmp_path):
    from app.main import edit_draft, DraftUpdate
    p,q,prospect=setup_data(db_path,monkeypatch,tmp_path)
    conn=db.connect();draft=conn.execute('INSERT INTO emails(prospect_id,subject,body,created_at,rationale) VALUES(?,?,?,?,?)',(prospect,'A','B',db.utcnow(),'why')).lastrowid;conn.commit();conn.close()
    edited=edit_draft(p,draft,DraftUpdate(subject='New',body='Edited'))
    assert edited['original_id']==draft and edited['rationale']=='why'
    conn=db.connect(); assert conn.execute('SELECT body FROM emails WHERE id=?',(draft,)).fetchone()[0]=='B';conn.close()

def test_score_rejects_stale_context(db_path, monkeypatch, tmp_path):
    from app import batch
    p,q,prospect=setup_data(db_path,monkeypatch,tmp_path)
    conn=db.connect();conn.execute("UPDATE icps SET context_hash='old' WHERE product_id=?",(p,));conn.commit()
    with pytest.raises(ValueError,match='regenerate'): batch.score_and_store_prospect(conn,prospect)
    conn.close()
