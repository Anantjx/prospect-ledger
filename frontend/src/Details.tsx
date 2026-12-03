import React from 'react';
import type {Row} from './types';
function display(key:string, value:unknown):React.ReactNode {
  if(value === null || value === undefined || value === '') return '—';
  if(typeof value === 'string' && (key.endsWith('_json') || key === 'summary' || key === 'statement')) {
    try { return display(key.replace('_json',''), JSON.parse(value)); } catch { /* plain text */ }
  }
  if(Array.isArray(value)) return value.length ? <ul>{value.map((v,i)=><li key={i}>{display('',v)}</li>)}</ul> : '—';
  if(typeof value === 'object') return <dl>{Object.entries(value as Record<string,unknown>).map(([k,v])=><React.Fragment key={k}><dt>{k.replace(/_/g,' ')}</dt><dd>{display(k,v)}</dd></React.Fragment>)}</dl>;
  return String(value);
}
export function Details({title,rows}:{title:string,rows?:Row[]}) {
 return <details><summary>{title} <span>{rows?.length??0}</span></summary>{rows?.length ? rows.map((r,i)=><article className="record" key={r.id??i}><dl>{Object.entries(r).filter(([k])=>!['payload_json','page_embedding','source_hash'].includes(k)).map(([k,v])=><React.Fragment key={k}><dt>{k.replace(/_/g,' ')}</dt><dd>{display(k,v)}</dd></React.Fragment>)}</dl></article>):<p className="hint">No records yet.</p>}</details>;
}
