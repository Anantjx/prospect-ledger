import React,{useEffect,useState} from 'react';
import type {Row} from './types';
import {api} from './api';
export function Outreach({product,prospect,drafts,refresh}:{product:string,prospect:string,drafts:Row[],refresh:()=>void}) {
 const draft=drafts.find(d=>String(d.prospect_id)===prospect);
 const [subject,S]=useState(''),[body,B]=useState(''),[message,M]=useState('');
 useEffect(()=>{S(draft?.subject||'');B(draft?.body||'');M('')},[product,prospect,draft?.id]);
 const text=`Subject: ${subject}\n\n${body}`;
 async function save(){try{await api(`/products/${product}/drafts/${draft?.id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject,body})});M('Edited draft saved as a new version.');refresh()}catch(e){M(String(e))}}
 async function copy(){try{await api(`/products/${product}/drafts/${draft?.id}/review`);await navigator.clipboard.writeText(text);M('Copied to clipboard.')}catch(e){M(`Clipboard unavailable: ${String(e)}`)}}
 async function download(){try{await api(`/products/${product}/drafts/${draft?.id}/review`);const url=URL.createObjectURL(new Blob([text],{type:'text/plain'}));const a=document.createElement('a');a.href=url;a.download='prospect-ledger-draft.txt';a.click();URL.revokeObjectURL(url)}catch(e){M(String(e))}}
 if(!draft) return <p className="hint">Select a prospect with a completed draft.</p>;
 return <div><p className="hint">Draft only · Review every claim before use. Model rationale is not independently verified.</p><label>Subject<input value={subject} onChange={e=>S(e.target.value)}/></label><label>Message<textarea value={body} onChange={e=>B(e.target.value)}/></label><p><strong>Grounding status:</strong> {draft.evidence_status || 'unknown'} {draft.stale ? '· stale — regenerate' : ''}</p><p><strong>Rationale:</strong> {draft.rationale || 'Not supplied'}</p><p><strong>Evidence references:</strong> {draft.evidence_json || 'None'}</p><div className="actions"><button disabled={!subject.trim()||!body.trim()} onClick={save}>Save edited version</button><button onClick={copy}>Copy</button><button onClick={download}>Export text</button></div><p role="status">{message}</p></div>;
}
