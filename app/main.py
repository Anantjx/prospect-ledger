"""FastAPI entry point for the local Harvey service."""

from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app import batch, db, hardware, llm_client, prospects, pipeline, reviews
from app.queue_worker import QueueWorker
from app.workflows import engine


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    conn = db.connect()
    try:
        db.init_db(conn)
    finally:
        conn.close()

    batch.register_batch_handlers()
    engine.register()
    pipeline.register()
    worker = QueueWorker()
    application.state.queue_worker = worker
    worker.start()
    try:
        yield
    finally:
        worker.stop()


app = FastAPI(
    title="Prospect Ledger",
    version="0.1.0",
    description="Local sales research, prospect review and outreach drafting. AI runs through Ollama.",
    lifespan=lifespan,
)
app.include_router(reviews.router)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    docs_path: str = ""


def _prospect_response(row) -> dict:
    result = dict(row)
    result.pop("page_embedding", None)
    return result


@app.post("/api/products", status_code=201, tags=["products"])
def api_create_product(request: ProductCreate) -> dict:
    conn = db.connect()
    try:
        product_id = db.create_product(
            conn, name=request.name, description=request.description, docs_path=request.docs_path
        )
        conn.commit()
        product = db.get_product(conn, product_id)
        return dict(product)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        conn.close()


@app.get("/api/products", tags=["products"])
def api_list_products() -> list[dict]:
    conn = db.connect()
    try:
        return [dict(product) for product in db.list_products(conn)]
    finally:
        conn.close()


@app.get("/api/products/{product_id}/prospects", tags=["prospects"])
def api_list_prospects(product_id: int) -> list[dict]:
    conn = db.connect()
    try:
        if db.get_product(conn, product_id) is None:
            raise HTTPException(status_code=404, detail="product not found")
        return [_prospect_response(prospect) for prospect in db.list_prospects(conn, product_id)]
    finally:
        conn.close()


@app.post("/api/products/{product_id}/prospects/import", status_code=201, tags=["prospects"])
async def api_import_prospects(product_id: int, request: Request) -> dict:
    try:
        csv_text = (await request.body()).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded") from exc
    conn = db.connect()
    try:
        imported = prospects.import_prospects_csv(
            conn, product_id=product_id, csv_text=csv_text
        )
        return {"product_id": product_id, "imported": imported}
    except prospects.ProductNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except prospects.ProspectImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail="CSV import violates a data constraint") from exc
    finally:
        conn.close()


@app.get("/api/prospects/{prospect_id}", tags=["prospects"])
def api_get_prospect(prospect_id: int) -> dict:
    conn = db.connect()
    try:
        prospect = db.get_prospect(conn, prospect_id)
        if prospect is None:
            raise HTTPException(status_code=404, detail="prospect not found")
        return _prospect_response(prospect)
    finally:
        conn.close()


@app.put("/api/prospects/{prospect_id}/page", tags=["prospects"])
async def api_store_prospect_page(prospect_id: int, request: Request) -> dict:
    try:
        page_text = (await request.body()).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="page text must be UTF-8 encoded") from exc
    conn = db.connect()
    try:
        page_path = prospects.store_prospect_page(
            conn, prospect_id=prospect_id, text=page_text
        )
        import hashlib
        conn.execute("UPDATE signals SET active=0 WHERE prospect_id=?", (prospect_id,))
        conn.execute("INSERT INTO prospect_sources(prospect_id,source_ref,content_hash,content,method,created_at) VALUES(?,?,?,?,?,?)", (prospect_id, page_path, hashlib.sha256(page_text.encode()).hexdigest(), page_text, 'local-text', db.utcnow()))
        conn.commit()
        return {"prospect_id": prospect_id, "page_text_path": page_path}
    except prospects.ProspectNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    finally:
        conn.close()


@app.get("/api/prospects/{prospect_id}/page", response_class=PlainTextResponse, tags=["prospects"])
def api_load_prospect_page(prospect_id: int) -> PlainTextResponse:
    conn = db.connect()
    try:
        page_text = prospects.load_prospect_page(conn, prospect_id)
        return PlainTextResponse(page_text, media_type="text/plain; charset=utf-8")
    except prospects.ProspectNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except prospects.ProspectPageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        conn.close()


@app.post("/api/prospects/{prospect_id}/score", status_code=202, tags=["prospects"])
def api_queue_prospect_score(prospect_id: int) -> dict:
    conn = db.connect()
    try:
        if db.get_prospect(conn, prospect_id) is None:
            raise HTTPException(status_code=404, detail="prospect not found")
        task_id = db.enqueue_task(conn, batch.SCORE_PROSPECT_TASK, {"prospect_id": prospect_id})
        return {"task_id": task_id, "status": "queued", "requires_ollama": False}
    finally:
        conn.close()


@app.get("/api/hardware", tags=["system"])
def api_hardware() -> dict:
    """Report detected RAM, CPU count, NVIDIA VRAM, tier, and model recommendation."""
    return hardware.detect().as_dict()


@app.get("/api/status", tags=["system"])
def api_status() -> dict:
    """Return local Ollama availability and persistent queue status."""
    hw = hardware.detect()
    configured_model = os.environ.get("DEFAULT_MODEL", "").strip()
    conn = db.connect()
    try:
        queue = db.queue_counts(conn)
        latest_inference = db.latest_inference(conn)
    finally:
        conn.close()
    try:
        ollama_available = llm_client.ollama_up()
        ollama_state = "available" if ollama_available else "unavailable"
        ollama_message = None
        if ollama_available and latest_inference and latest_inference["status"] == "error:timeout":
            ollama_state = "slow"
            ollama_message = (
                "Ollama is reachable, but the last model request timed out; "
                "the model may be slow."
            )
    except llm_client.OllamaTimeout as exc:
        ollama_available = None
        ollama_state = "slow"
        ollama_message = f"Local Ollama is responding slowly; the model may still be loading. {exc}"
    except llm_client.OllamaResponseError as exc:
        ollama_available = False
        ollama_state = "error"
        ollama_message = str(exc)
    ollama = {
        "available": ollama_available,
        "state": ollama_state,
        "url": llm_client.OLLAMA_URL,
        "model": configured_model or hw.recommended_model,
        "last_inference": (
            {
                "task": latest_inference["task"],
                "status": latest_inference["status"],
                "created_at": latest_inference["created_at"],
            }
            if latest_inference
            else None
        ),
    }
    if ollama_message:
        ollama["message"] = ollama_message
    return {
        "service": "ok",
        "ai_mode": "local-only",
        "ollama": ollama,
        "hardware": hw.as_dict(),
        "queue": queue,
    }


class WorkflowRequest(BaseModel):
    product_id: int
    prospect_id: int | None = None
    reply_text: str = ""

@app.post("/api/workflows/{stage}", status_code=202, tags=["workflows"])
def queue_workflow(stage: str, request: WorkflowRequest) -> dict:
    if stage not in engine.SCHEMAS:
        raise HTTPException(status_code=404, detail="unknown workflow")
    conn = db.connect()
    try:
        if db.get_product(conn, request.product_id) is None:
            raise HTTPException(status_code=404, detail="product not found")
        if stage not in ("profile", "icp"):
            prospect = db.get_prospect(conn, request.prospect_id) if request.prospect_id else None
            if not prospect or prospect["product_id"] != request.product_id:
                raise HTTPException(status_code=404, detail="prospect not found for product")
        task_id = db.enqueue_task(conn, "workflow.run", {"stage": stage, **request.model_dump()})
        return {"task_id": task_id, "status": "queued"}
    finally:
        conn.close()

@app.get("/api/activity/{kind}", tags=["activity"])
def activity(kind: str) -> list[dict]:
    tables = {"queue": "task_queue", "inference": "inference_log"}
    if kind not in tables:
        raise HTTPException(status_code=404, detail="unknown activity")
    conn = db.connect()
    try:
        return [dict(row) for row in conn.execute(f"SELECT * FROM {tables[kind]} ORDER BY id DESC LIMIT 200")]
    finally:
        conn.close()

@app.get("/api/products/{product_id}/intelligence", tags=["workflows"])
def intelligence(product_id: int) -> dict:
    conn = db.connect()
    try:
        if not db.get_product(conn, product_id):
            raise HTTPException(status_code=404, detail="product not found")
        import hashlib
        product = db.get_product(conn, product_id)
        context_hash = hashlib.sha256((product['name']+'\0'+product['description']+'\0'+product['company_info']).encode()).hexdigest()
        result = {}
        for table in ("business_profiles", "icps"):
            result[table] = [dict(r) for r in conn.execute(f"SELECT * FROM {table} WHERE product_id=? ORDER BY id DESC", (product_id,))]
            for row in result[table]:
                row.pop("embedding", None)
                row['stale'] = bool(row.get('context_hash') and row['context_hash'] != context_hash)
        latest_icp = result['icps'][0]['id'] if result['icps'] and not result['icps'][0]['stale'] else None
        source_hashes = {}
        for p in db.list_prospects(conn, product_id):
            try:
                text = prospects.load_prospect_page(conn,p['id']) if p['page_text_path'] else ''
                source_hashes[p['id']] = hashlib.sha256(text.encode()).hexdigest() if text else ''
            except (FileNotFoundError, prospects.ProspectPageError):
                source_hashes[p['id']] = ''
        for table in ("prospect_research", "signals", "problem_statements", "scores", "emails", "replies"):
            rows = conn.execute(f"SELECT t.* FROM {table} t JOIN prospects p ON p.id=t.prospect_id WHERE p.product_id=? ORDER BY t.id DESC", (product_id,))
            result[table] = [dict(row) for row in rows]
            for row in result[table]:
                row.pop("embedding", None)
                if table != 'replies':
                    row['stale'] = not row.get('icp_id') or row['icp_id'] != latest_icp or not row.get('source_hash') or row['source_hash'] != source_hashes.get(row['prospect_id'])
                    if table == 'signals' and not row.get('active'):
                        row['stale'] = True
        return result
    finally:
        conn.close()


@app.post("/api/products/{product_id}/pipeline/{prospect_id}", status_code=202, tags=["pipeline"])
def run_pipeline(product_id: int, prospect_id: int) -> dict:
    conn = db.connect()
    try:
        run, task = pipeline.enqueue(conn, product_id, prospect_id)
        return {"run_id":run, "task_id":task, "status":"queued"}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    finally:
        conn.close()

@app.get("/api/products/{product_id}/pipeline", tags=["pipeline"])
def list_pipeline(product_id: int) -> list[dict]:
    conn = db.connect()
    try:
        rows = conn.execute("SELECT * FROM pipeline_runs WHERE product_id=? ORDER BY id DESC LIMIT 100", (product_id,))
        runs = [dict(row) for row in rows]
        for run in runs:
            run["steps"] = [dict(row) for row in conn.execute("SELECT * FROM pipeline_steps WHERE run_id=? ORDER BY id", (run["id"],))]
        return runs
    finally:
        conn.close()

@app.post("/api/tasks/{task_id}/retry", status_code=202, tags=["activity"])
def retry_task(task_id: int) -> dict:
    conn = db.connect()
    try:
        row = conn.execute("SELECT status FROM task_queue WHERE id=?", (task_id,)).fetchone()
        if not row: raise HTTPException(status_code=404, detail="task not found")
        if row["status"] != "failed": raise HTTPException(status_code=409, detail="only failed tasks can be retried")
        conn.execute("UPDATE task_queue SET status='queued',attempts=0,last_error=NULL,next_attempt_at=NULL,updated_at=? WHERE id=?", (db.utcnow(),task_id))
        conn.commit()
        return {"task_id":task_id,"status":"queued"}
    finally:
        conn.close()


class ProductUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ''
    company_info: str = ''

@app.put('/api/products/{product_id}', tags=['products'])
def update_product(product_id: int, request: ProductUpdate):
    conn = db.connect()
    try:
        if not db.get_product(conn, product_id): raise HTTPException(404, 'product not found')
        conn.execute('UPDATE products SET name=?,description=?,company_info=?,updated_at=? WHERE id=?', (request.name.strip(),request.description,request.company_info,db.utcnow(),product_id))
        conn.execute('UPDATE signals SET active=0 WHERE prospect_id IN (SELECT id FROM prospects WHERE product_id=?)', (product_id,))
        conn.commit()
        return dict(db.get_product(conn,product_id))
    finally: conn.close()

class DraftUpdate(BaseModel):
    subject: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1, max_length=50000)

@app.put('/api/products/{product_id}/drafts/{draft_id}', tags=['outreach'])
def edit_draft(product_id: int, draft_id: int, request: DraftUpdate):
    conn = db.connect()
    try:
        row=conn.execute('SELECT e.* FROM emails e JOIN prospects p ON p.id=e.prospect_id WHERE e.id=? AND p.product_id=?',(draft_id,product_id)).fetchone()
        if not row: raise HTTPException(404,'draft not found for product')
        prospect = db.get_prospect(conn,row['prospect_id'])
        if prospect['do_not_contact'] or (prospect['contact_email'] and conn.execute('SELECT 1 FROM contact_suppressions WHERE email=?',(prospect['contact_email'].strip().lower(),)).fetchone()): raise HTTPException(409,'prospect is marked do not contact')
        cur=conn.execute('INSERT INTO emails(prospect_id,subject,body,word_count,created_at,rationale,evidence_json,source_hash,icp_id,original_id,evidence_status) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(row['prospect_id'],request.subject,request.body,len(request.body.split()),db.utcnow(),row['rationale'],row['evidence_json'],row['source_hash'],row['icp_id'],row['original_id'] or row['id'],row['evidence_status']))
        conn.commit()
        return dict(conn.execute('SELECT * FROM emails WHERE id=?',(cur.lastrowid,)).fetchone())
    finally: conn.close()

@app.get('/api/prospects/{prospect_id}/sources', tags=['prospects'])
def sources(prospect_id:int):
    conn=db.connect()
    try:
        if not db.get_prospect(conn,prospect_id): raise HTTPException(404,'prospect not found')
        return [dict(r) for r in conn.execute('SELECT * FROM prospect_sources WHERE prospect_id=? ORDER BY id DESC',(prospect_id,))]
    finally: conn.close()


class ImportedPage(BaseModel):
    content: str = Field(min_length=1, max_length=2000000)
    source_ref: str = Field(default='', max_length=2048)
    html: bool = False

@app.post('/api/prospects/{prospect_id}/sources', tags=['prospects'])
def import_source(prospect_id: int, request: ImportedPage):
    from bs4 import BeautifulSoup
    import hashlib
    content = request.content
    if request.html:
        soup = BeautifulSoup(content, 'html.parser')
        for node in soup(['script','style','noscript','template']): node.decompose()
        content = soup.get_text(' ', strip=True)
    if not content.strip(): raise HTTPException(422,'no usable text found')
    conn=db.connect()
    try:
        if not db.get_prospect(conn,prospect_id): raise HTTPException(404,'prospect not found')
        prospects.store_prospect_page(conn, prospect_id=prospect_id, text=content)
        conn.execute('UPDATE signals SET active=0 WHERE prospect_id=?', (prospect_id,))
        cur=conn.execute('INSERT INTO prospect_sources(prospect_id,source_ref,content_hash,content,method,created_at) VALUES(?,?,?,?,?,?)', (prospect_id,request.source_ref,hashlib.sha256(content.encode()).hexdigest(),content,'imported-html' if request.html else 'imported-text',db.utcnow()))
        conn.commit()
        return {'id':cur.lastrowid,'content_hash':hashlib.sha256(content.encode()).hexdigest()}
    finally: conn.close()

@app.get('/api/readiness', tags=['system'])
def readiness():
    from app import embeddings
    selected = llm_client._resolve_model(None)
    models=[]; error=None
    try:
        with llm_client._client(llm_client.UP_TIMEOUT) as client:
            response=client.get('/api/tags'); response.raise_for_status()
            models=[{'name':x.get('name'), 'digest':x.get('digest')} for x in response.json().get('models', []) if isinstance(x,dict)]
    except Exception as exc:
        error=f'{type(exc).__name__}: {exc}'
    return {'selected_model':selected, 'installed_models':models, 'selected_installed':any(m['name'] == selected or m['name'] == selected+':latest' for m in models), 'ollama_error':error, 'embedding_model':embeddings.DEFAULT_MODEL, 'embedding_status':'not checked', 'hardware':hardware.details()}

class PublicResearchRequest(BaseModel):
    url: str = Field(min_length=1,max_length=2048)

@app.post('/api/products/{product_id}/prospects/{prospect_id}/collect', tags=['research'])
def collect_public(product_id:int, prospect_id:int, request:PublicResearchRequest):
    """One explicitly requested public page; no JavaScript or crawling."""
    from app.research.public import collect, ResearchError
    conn=db.connect()
    try:
        prospect=db.get_prospect(conn,prospect_id)
        if not prospect or prospect['product_id']!=product_id: raise HTTPException(404,'prospect not found for product')
    finally: conn.close()
    try: result=collect(request.url)
    except ResearchError as exc: raise HTTPException(400,str(exc)) from exc
    saved=import_source(prospect_id, ImportedPage(content=result['text'],source_ref=result['final_url']))
    conn=db.connect()
    try:
        conn.execute('UPDATE prospect_sources SET requested_url=?,access_status=?,method=? WHERE id=?', (result['requested_url'],result['status'],result['method'],saved['id']))
        conn.commit()
    finally: conn.close()
    return {**{k:v for k,v in result.items() if k!='text'},**saved}


@app.get('/api/products/{product_id}/drafts/{draft_id}/review', tags=['outreach'])
def review_draft(product_id: int, draft_id: int):
    """Recheck suppression and provenance at copy/export time."""
    import hashlib
    conn=db.connect()
    try:
        row=conn.execute('SELECT e.* FROM emails e JOIN prospects p ON p.id=e.prospect_id WHERE e.id=? AND p.product_id=?',(draft_id,product_id)).fetchone()
        if not row: raise HTTPException(404,'draft not found for product')
        prospect=db.get_prospect(conn,row['prospect_id'])
        if prospect['do_not_contact'] or (prospect['contact_email'] and conn.execute('SELECT 1 FROM contact_suppressions WHERE email=?',(prospect['contact_email'].strip().lower(),)).fetchone()):
            raise HTTPException(409,'prospect is marked do not contact')
        product=db.get_product(conn,product_id)
        current=hashlib.sha256((product['name']+'\0'+product['description']+'\0'+product['company_info']).encode()).hexdigest()
        icp=conn.execute('SELECT id,context_hash FROM icps WHERE product_id=? ORDER BY id DESC LIMIT 1',(product_id,)).fetchone()
        try: page=prospects.load_prospect_page(conn,prospect['id'])
        except (FileNotFoundError, prospects.ProspectPageError): page=''
        if not icp or not icp['context_hash'] or icp['context_hash']!=current or row['icp_id']!=icp['id'] or not page or row['source_hash']!=hashlib.sha256(page.encode()).hexdigest():
            raise HTTPException(409,'Draft provenance is stale or unknown; generate a new draft')
        return {'allowed':True,'evidence_status':row['evidence_status'],'human_review_required':True}
    finally: conn.close()
