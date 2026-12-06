import React, {useEffect, useState, useRef} from 'react';
import {api} from './api';
import type {Row} from './types';
import {Details} from './Details';
import {Overview} from './Overview';
import {Outreach} from './Outreach';
import {ProductEditor} from './ProductEditor';
import {ProspectTable} from './ProspectTable';
import {ReviewBoard} from './ReviewBoard';
import {createRoot} from 'react-dom/client';
import './style.css';
export function App(){
 const [productRows,setProducts]=useState<Row[]>();
 const [prospectRows,setProspects]=useState<Row[]>();
 const [product,SP]=useState(''),[prospect,SPS]=useState(''),[data,D]=useState<Row>({}),[status,S]=useState<Row>({}),[ready,Ready]=useState<Row>({}),[queue,Q]=useState<Row[]>([]),[runs,SR]=useState<Row[]>([]),[logs,L]=useState<Row[]>([]),[tab,T]=useState('Overview'),[name,N]=useState(''),[desc,DS]=useState(''),[page,PG]=useState(''),[reply,R]=useState(''),[url,U]=useState(''),[error,E]=useState(''),[notice,NT]=useState('');
 const products=productRows ?? [];
 const prospects=prospectRows ?? [];
 const activeProduct=products.find(row=>String(row.id)===product);
 const selected=useRef(product); const generation=useRef(0);
 async function refresh(){
  const key=selected.current;
  const request=++generation.current;
  try {
   const [products,system,queue,logs,readiness]=await Promise.all([api('/products'),api('/status'),api('/activity/queue'),api('/activity/inference'),api('/readiness')]);
   if(request!==generation.current || key!==selected.current) return;
   setProducts(products); S(system); Q(queue); L(logs); Ready(readiness);
   if(key){
    const [prospects,intelligence,pipeline]=await Promise.all([api(`/products/${key}/prospects`),api(`/products/${key}/intelligence`),api(`/products/${key}/pipeline`)]);
    if(request!==generation.current || key!==selected.current) return;
    setProspects(prospects); D(intelligence); SR(pipeline);
   }
   E('');
  } catch(e) {
   if(request===generation.current) E(String(e));
  }
 }
 useEffect(()=>{refresh();const id=setInterval(refresh,10000);return()=>{clearInterval(id);generation.current++}},[product]);
 async function act(fn:()=>Promise<unknown>,message:string){try{await fn();NT(message);E('');await refresh()}catch(e){E(String(e));NT('')}}
 async function run(stage:string){await act(()=>api(`/workflows/${stage}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({product_id:Number(product),prospect_id:prospect?Number(prospect):null,reply_text:reply})}),'Task queued. Check activity for completion or failure.');}
 const productSelection=<label className="selector">
  Active product
  <select value={product} onChange={e=>selectProduct(e.target.value)}>
   <option value="">Select product</option>
   {products.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}
  </select>
 </label>;
 const labels=['Overview','Products','Prospects','Review Board','Intelligence','Outreach','Replies','Activity'];
 return <div className="layout"><aside><div className="brand"><img className="mark" src="/prospect-ledger.svg" alt=""/><span>Prospect Ledger<small>LOCAL SALES WORKSPACE</small></span></div><p className="navlabel">WORKSPACE</p><nav aria-label="Workspace">{labels.map(x=><button className={tab===x?'active':''} aria-current={tab===x?'page':undefined} key={x} onClick={()=>T(x)}>{x}</button>)}</nav><div className="asidefoot">Local workspace<br/><small>Based on Meridian and Harvey/Sellbird</small></div></aside><main><header><span>WORKSPACE / {tab.toUpperCase()}</span><button className="ghost" onClick={refresh}>↻ &nbsp; Refresh</button></header><div className="content">{error&&<div className="alert" role="alert">{error}</div>}{notice&&<div className="notice" role="status">{notice}</div>}
 {tab==='Overview'&&<Overview
  productCount={productRows?.length}
  prospectCount={prospectRows?.length}
  productName={activeProduct && (activeProduct.name || `Product #${activeProduct.id}`)}
  productSelection={productSelection}
  status={status}
  readiness={ready}
  latestRun={runs[0]}
  navigate={T}
 />}
 {tab==='Products'&&<><div className="eyebrow">01 / CONTEXT</div><h1>Product workspace</h1><p className="lede">Give each product its own context and ideal customer profile.</p><section><h2>Create a product</h2><label>Product name<input value={name} onChange={e=>N(e.target.value)}/></label><label>Company and product description<textarea value={desc} onChange={e=>DS(e.target.value)}/></label><button disabled={!name.trim()} onClick={()=>act(()=>api('/products',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,description:desc})}),'Product created.')}>Create product</button></section>{productSelection}<ProductEditor product={activeProduct} refresh={refresh}/><section><h2>Local model workflows</h2><p>Generation is queued and never represented as completed until the task finishes.</p><div className="actions"><button disabled={!product} onClick={()=>run('profile')}>Generate business profile</button><button disabled={!product} onClick={()=>run('icp')}>Generate product ICP</button></div><Details title="Profiles" rows={data.business_profiles}/><Details title="ICP versions" rows={data.icps}/></section></>}
 {tab==='Prospects'&&<><div className="eyebrow">02 / RESEARCH</div><h1>Prospect workspace</h1>{productSelection}<section><h2>Import CSV</h2><p>Requires a company_name column. Imported rows belong to the selected product.</p><input aria-label="CSV file" type="file" accept=".csv,text/csv" disabled={!product} onChange={e=>{const f=e.target.files?.[0];if(f) f.text().then(text=>act(()=>api(`/products/${product}/prospects/import`,{method:'POST',body:text}),'CSV imported.'));}}/></section><ProspectSelect/><section><h2>Local evidence</h2><p>Paste previously collected text. No internet request is made.</p><label>Source text<textarea value={page} onChange={e=>PG(e.target.value)}/></label><button disabled={!prospect||!page.trim()} onClick={()=>act(()=>api(`/prospects/${prospect}/page`,{method:'PUT',body:page}),'Evidence saved.')}>Save source text</button></section><section><h2>Optional public research</h2><p>Explicitly collect one public page; robots and address checks apply. Dynamic pages are not supported.</p><label>Public URL<input value={url} onChange={e=>U(e.target.value)} placeholder="https://example.org"/></label><button disabled={!prospect||!url.trim()} onClick={()=>act(()=>api(`/products/${product}/prospects/${prospect}/collect`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})}),'Page collected.')}>Collect page</button></section><ProspectTable prospects={prospects} scores={data.scores||[]} onSelect={SPS}/></>}
 {tab==='Review Board'&&<><div className="eyebrow">PROSPECT QUALIFICATION</div><h1>Prospect review board</h1><p className="lede">Record your decisions, keep review notes, and export the shortlist for your active product.</p>{productSelection}<ReviewBoard key={product} product={product} prospects={prospectRows} refresh={refresh} openProspects={()=>T('Prospects')}/></>}
 {tab==='Intelligence'&&<><div className="eyebrow">03 / EVIDENCE TO OUTREACH</div><h1>Inspect the reasoning.</h1><p className="lede">Source evidence → signals → inferred problem → deterministic score.</p>{productSelection}<ProspectSelect/><section><div className="actions"><button disabled={!prospect} onClick={()=>act(()=>api(`/products/${product}/pipeline/${prospect}`,{method:'POST'}),'Pipeline queued.')}>Run connected pipeline</button>{['research','signals','problem'].map(x=><button key={x} disabled={!prospect} onClick={()=>run(x)}>Run {x}</button>)}<button disabled={!prospect} onClick={()=>act(()=>api(`/prospects/${prospect}/score`,{method:'POST'}),'Score task queued.')}>Score prospect</button></div><p className="hint">Signals are checked against stored page text. Generated interpretations require review.</p>{['prospect_research','signals','problem_statements','scores'].map(x=><Details key={x} title={x.replace(/_/g,' ')} rows={(data[x]||[]).filter((r:Row)=>!prospect||String(r.prospect_id)===prospect)}/>)}</section></>}
 {tab==='Outreach'&&<><div className="eyebrow">04 / OUTREACH STUDIO</div><h1>Draft with context.</h1><p className="lede">Draft only. Review every claim before copying; no messages are sent.</p>{productSelection}<ProspectSelect/><section><button disabled={!prospect} onClick={()=>run('email')}>Generate draft</button><Outreach product={product} prospect={prospect} drafts={data.emails||[]} refresh={refresh}/><Details title="Draft history" rows={(data.emails||[]).filter((r:Row)=>!prospect||String(r.prospect_id)===prospect)}/></section></>}
 {tab==='Replies'&&<><div className="eyebrow">05 / REPLY INTELLIGENCE</div><h1>Understand the response.</h1>{productSelection}<ProspectSelect/><section><label>Reply text<textarea value={reply} onChange={e=>R(e.target.value)}/></label><button disabled={!prospect||!reply.trim()} onClick={()=>run('reply')}>Classify reply</button><p>Unsubscribe and rejection mark the prospect do-not-contact. No reply is sent.</p><Details title="Reply history" rows={data.replies}/></section></>}
 {tab==='Activity'&&<><div className="eyebrow">06 / OBSERVABILITY</div><h1>Local activity</h1><p className="lede">Inspect product pipeline runs and workspace-wide task and inference records.</p><section><h2>Product pipeline</h2>{productSelection}<Details title="Pipeline runs and stages" rows={runs}/></section><section><h2>Task queue</h2><Details title="Recent tasks" rows={queue}/>{queue.filter(t=>t.status==='failed').map(t=><button key={t.id} onClick={()=>act(()=>api(`/tasks/${t.id}/retry`,{method:'POST'}),'Task queued for retry.')}>Retry task #{t.id}</button>)}</section><section><h2>Inference observatory</h2><p>Token counts measure local usage.</p><Details title="Recent local calls" rows={logs}/></section></>}
 </div></main></div>;
 function selectProduct(id:string){
  selected.current=id;
  generation.current++;
  SP(id); SPS(''); D({}); setProspects(undefined); SR([]); PG(''); R('');
 }
 function ProspectSelect(){return <label className="selector">Prospect<select value={prospect} onChange={e=>SPS(e.target.value)}><option value="">Select prospect</option>{prospects.map(p=><option key={p.id} value={p.id}>{p.company_name}</option>)}</select></label>}
}
const root=document.getElementById('root'); if(root) createRoot(root).render(<App/>);
