"""Resumable product/prospect pipeline using the existing persistent queue."""
import hashlib
from app import batch, db, prospects
from app.workflows import engine
from app.queue_worker import register_handler

STAGES = ('profile', 'icp', 'research', 'signals', 'problem', 'score', 'email')

def enqueue(conn, product_id: int, prospect_id: int) -> tuple[int, int]:
    prospect = db.get_prospect(conn, prospect_id)
    if not prospect or prospect['product_id'] != product_id:
        raise ValueError('prospect not found for product')
    # Serialise duplicate check + insertion across competing API requests.
    conn.execute('BEGIN IMMEDIATE')
    try:
        existing = conn.execute("SELECT r.id, q.id AS task_id FROM pipeline_runs r JOIN task_queue q ON json_extract(q.payload_json, '$.run_id') = r.id WHERE r.product_id=? AND json_extract(q.payload_json, '$.prospect_id')=? AND q.task_type='pipeline.run' AND q.status IN ('queued','running') ORDER BY r.id DESC LIMIT 1", (product_id,prospect_id)).fetchone()
        if existing:
            conn.commit(); return existing['id'],existing['task_id']
        now=db.utcnow()
        product_row = db.get_product(conn,product_id)
        context_hash = hashlib.sha256((product_row['name']+'\0'+product_row['description']+'\0'+product_row['company_info']).encode()).hexdigest()
        page = prospects.load_prospect_page(conn,prospect_id) if prospect['page_text_path'] else ''
        source_hash = hashlib.sha256(page.encode()).hexdigest()
        run=conn.execute("INSERT INTO pipeline_runs(product_id,status,created_at,context_hash,source_hash) VALUES(?, 'queued', ?, ?, ?)",(product_id,now,context_hash,source_hash)).lastrowid
        for stage in STAGES:
            conn.execute("INSERT INTO pipeline_steps(run_id,step_name,status) VALUES(?,?,'queued')",(run,stage))
        # enqueue_task commits, so use a single insert here for atomicity.
        import json
        task=conn.execute("INSERT INTO task_queue(task_type,payload_json,status,created_at,updated_at) VALUES(?,?,'queued',?,?)",('pipeline.run',json.dumps({'run_id':run,'product_id':product_id,'prospect_id':prospect_id}),now,now)).lastrowid
        conn.commit(); return int(run),int(task)
    except Exception:
        conn.rollback(); raise

def handle(payload: dict) -> None:
    run, product, prospect = int(payload['run_id']), int(payload['product_id']), int(payload['prospect_id'])
    conn=db.connect()
    try:
        conn.execute("UPDATE pipeline_runs SET status='running', started_at=COALESCE(started_at,?) WHERE id=?",(db.utcnow(),run));conn.commit()
        for stage in STAGES:
            row=conn.execute('SELECT status FROM pipeline_steps WHERE run_id=? AND step_name=?',(run,stage)).fetchone()
            if row is None: raise ValueError('pipeline step missing')
            snapshot = conn.execute('SELECT context_hash,source_hash,icp_id FROM pipeline_runs WHERE id=?',(run,)).fetchone()
            product_row = db.get_product(conn,product)
            current = hashlib.sha256((product_row['name']+'\0'+product_row['description']+'\0'+product_row['company_info']).encode()).hexdigest()
            prospect_row = db.get_prospect(conn,prospect)
            page = prospects.load_prospect_page(conn,prospect) if prospect_row['page_text_path'] else ''
            current_source = hashlib.sha256(page.encode()).hexdigest()
            latest_icp = conn.execute('SELECT id FROM icps WHERE product_id=? ORDER BY id DESC LIMIT 1',(product,)).fetchone()
            if snapshot['context_hash'] and (snapshot['context_hash'] != current or snapshot['source_hash'] != current_source or (snapshot['icp_id'] is not None and (not latest_icp or snapshot['icp_id'] != latest_icp['id']))):
                conn.execute("UPDATE pipeline_runs SET status='failed',finished_at=? WHERE id=?", (db.utcnow(),run));conn.commit()
                raise ValueError('Pipeline inputs changed; create a new run')
            if row['status']=='done': continue
            conn.execute("UPDATE pipeline_steps SET status='running',last_error=NULL,started_at=? WHERE run_id=? AND step_name=?",(db.utcnow(),run,stage));conn.commit()
            try:
                product_row = db.get_product(conn, product)
                current = hashlib.sha256((product_row['name']+'\0'+product_row['description']+'\0'+product_row['company_info']).encode()).hexdigest()
                if stage in ('profile', 'icp'):
                    table = 'business_profiles' if stage == 'profile' else 'icps'
                    prior = conn.execute(f'SELECT context_hash FROM {table} WHERE product_id=? ORDER BY id DESC LIMIT 1', (product,)).fetchone()
                    if prior and prior['context_hash'] == current:
                        if stage == 'icp': conn.execute('UPDATE pipeline_runs SET icp_id=(SELECT id FROM icps WHERE product_id=? ORDER BY id DESC LIMIT 1) WHERE id=?', (product,run))
                        conn.execute("UPDATE pipeline_steps SET status='done',finished_at=? WHERE run_id=? AND step_name=?",(db.utcnow(),run,stage)); conn.commit(); continue
                if stage == 'score': batch.embed_and_score_prospect(conn,prospect)
                else: engine.execute(stage,product,prospect)
            except Exception as exc:
                conn.execute("UPDATE pipeline_steps SET status='failed',last_error=?,finished_at=? WHERE run_id=? AND step_name=?",(f'{type(exc).__name__}: {exc}',db.utcnow(),run,stage))
                conn.execute("UPDATE pipeline_runs SET status='failed',finished_at=? WHERE id=?",(db.utcnow(),run));conn.commit()
                raise
            if stage == 'icp': conn.execute('UPDATE pipeline_runs SET icp_id=(SELECT id FROM icps WHERE product_id=? ORDER BY id DESC LIMIT 1) WHERE id=?', (product,run))
            conn.execute("UPDATE pipeline_steps SET status='done',finished_at=? WHERE run_id=? AND step_name=?",(db.utcnow(),run,stage));conn.commit()
        conn.execute("UPDATE pipeline_runs SET status='done',finished_at=? WHERE id=?",(db.utcnow(),run));conn.commit()
    finally: conn.close()

def checked_handle(payload):
    from app import llm_client
    llm_client.require_installed()
    handle(payload)

def register(): register_handler('pipeline.run',checked_handle,requires_ollama=True)
