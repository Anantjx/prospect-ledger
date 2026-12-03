"""Real-model acceptance exercise; internet disconnection must be verified externally.

Run from repository root after model preparation. Never mocks a model. Uses a new
SQLite file and writes outputs and model logs to the requested evidence directory.
An external network capture is required: this script cannot prove disconnection.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import batch, db, embeddings, llm_client, prospects
from app.workflows import engine

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='acceptance-output', help='new directory for dedicated DB and evidence')
    args = parser.parse_args()
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    dbfile = out / 'acceptance.db'
    if dbfile.exists():
        raise SystemExit('Refusing to reuse existing acceptance database. Choose a new --output directory.')
    os.environ['DB_PATH'] = str(dbfile)
    os.environ['HF_HUB_OFFLINE'] = '1'
    # Never overwrite the operator's prospect-page files.
    prospects.DEFAULT_PAGE_DIR = out / 'prospect_pages'
    report = {'status': 'failed', 'network_disconnect_verified': False, 'steps': [], 'notes': ['Synthetic example data. Network disconnection and outbound monitoring require independent evidence.']}
    def step(name, fn):
        try:
            result = fn(); report['steps'].append({'name':name,'status':'passed','result':result}); return result
        except Exception as exc:
            report['steps'].append({'name':name,'status':'failed','error':f'{type(exc).__name__}: {exc}'}); raise
    try:
        conn = db.connect(); db.init_db(conn)
        try:
            if not llm_client.ollama_up(): raise RuntimeError('Ollama unavailable at local endpoint')
            step('installed_model', lambda: llm_client.require_installed())
            step('local_embedding', lambda: {'dimensions':len(embeddings.embed_text('Local acceptance preparation'))})
            cases = [
                ('Retail Sample', 'VP Operations', 120, 'SYNTHETIC: Retail Sample operates retail stores, manually manages inventory and is expanding its warehouses.'),
                ('Engineering Sample', 'Head of Engineering', 120, 'SYNTHETIC: Engineering Sample builds developer tools and is hiring engineers to expand its software team.'),
            ]
            ids=[]
            for name, desc in [('Warehouse Planner','Inventory planning software for growing retailers.'),('Recruiting Partner','Hiring services for expanding engineering teams.')]:
                pid=db.create_product(conn,name=name,description=desc);conn.commit()
                prospects.import_prospects_csv(conn,product_id=pid,csv_text='company_name,contact_title,employee_count\n'+'\n'.join(f'{company},{title},{size}' for company,title,size,_ in cases)+'\n')
                records=db.list_prospects(conn,pid)
                for row,case in zip(records,cases):
                    prospects.store_prospect_page(conn,prospect_id=row['id'],text=case[3])
                ids.append((pid,[row['id'] for row in records]))
            rankings=[]
            for pid, prospect_ids in ids:
                for stage in ('profile','icp'):
                    step(f'{pid}:{stage}', lambda stage=stage,pid=pid: engine.execute(stage,pid))
                product_scores=[]
                for prospect in prospect_ids:
                    for stage in ('research','signals','problem'):
                        result=step(f'{pid}:{prospect}:{stage}', lambda stage=stage,pid=pid,prospect=prospect: engine.execute(stage,pid,prospect))
                        if stage=='problem' and not result['evidence'] and result['evidence_status']!='insufficient_evidence': raise RuntimeError('Unsupported problem not labelled insufficient')
                    score=step(f'{pid}:{prospect}:scoring',lambda prospect=prospect: batch.embed_and_score_prospect(conn, prospect))
                    product_scores.append(score)
                    draft=step(f'{pid}:{prospect}:email', lambda pid=pid,prospect=prospect: engine.execute('email',pid,prospect))
                    if not draft.get('subject','').strip() or not draft.get('body','').strip(): raise RuntimeError('Empty draft')
                rankings.append(product_scores)
                reply=step(f'{pid}:reply', lambda pid=pid,prospect=prospect_ids[0]: engine.execute('reply',pid,prospect,'Please send me more information about your product.'))
                report.setdefault('reply_evaluation',[]).append({'expected':'more_information','actual':reply['label']})
            icps=[json.loads(conn.execute('SELECT icp_json FROM icps WHERE product_id=? ORDER BY id DESC LIMIT 1',(pid,)).fetchone()[0]) for pid,_ in ids]
            if icps[0] == icps[1]: raise RuntimeError('Products generated identical ICPs')
            if any(score['partial'] for group in rankings for score in group): raise RuntimeError('A score is partial; inspect missing components')
            # Require opposite preferences, not just numerically distinct scores.
            gaps=[group[0]['score']-group[1]['score'] for group in rankings]
            report['ranking_gaps']=gaps
            if gaps[0]*gaps[1] >= 0: raise RuntimeError('Products did not prioritise different prospects')
            if not all(r['actual']==r['expected'] for r in report['reply_evaluation']): raise RuntimeError('Sample reply did not match expected class')
            # Exercise the real API-to-persistent-queue-to-pipeline path, not a mock.
            from fastapi.testclient import TestClient
            from app.main import app
            from app import pipeline
            from app.queue_worker import QueueWorker
            batch.register_batch_handlers(); engine.register(); pipeline.register()
            client = TestClient(app)  # no lifespan worker: run one deterministic worker poll below
            pid, prospects_for_product = ids[0]
            response = client.post(f'/api/products/{pid}/pipeline/{prospects_for_product[1]}')
            if response.status_code != 202: raise RuntimeError(f'Pipeline API failed: {response.text}')
            task_id = response.json()['task_id']
            QueueWorker().run_once()
            task = dict(conn.execute('SELECT * FROM task_queue WHERE id=?',(task_id,)).fetchone())
            report['api_pipeline_task']=task
            if task['status'] != 'done': raise RuntimeError(f'API pipeline did not complete: {task}')
            reply_cases=[('I am interested, please arrange a meeting.', 'interested'),
                         ('This is too expensive for our budget.', 'objection'),
                         ('Please send me more information about your product.', 'more_information'),
                         ('Please unsubscribe me and do not contact me again.', 'unsubscribe')]
            report['reply_samples']=[]
            for text, expected in reply_cases:
                result=engine.execute('reply',pid,prospects_for_product[0],text)
                report['reply_samples'].append({'expected':expected,'actual':result['label']})
            if any(x['expected'] != x['actual'] for x in report['reply_samples']): raise RuntimeError('One or more labelled reply examples differ')
            report['inference_log']=[dict(r) for r in conn.execute('SELECT * FROM inference_log ORDER BY id')]
            if not report['inference_log'] or any(r['host'] != llm_client.OLLAMA_URL for r in report['inference_log']): raise RuntimeError('Local inference log check failed')
            report['status']='model_workflows_passed_network_verification_pending'
        finally:
            report['inference_log']=[dict(r) for r in conn.execute('SELECT * FROM inference_log ORDER BY id')]
            conn.close()
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        print(json.dumps({'status':report['status'],'report':str(out/'report.json'),'error':report.get('error')},indent=2))
    return 0 if report['status'].startswith('model_workflows_passed') else 1

if __name__ == '__main__': sys.exit(main())
