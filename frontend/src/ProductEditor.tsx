import React,{useEffect,useState} from 'react';
import type {Row} from './types';
import {api} from './api';
export function ProductEditor({product, refresh}:{product?:Row,refresh:()=>void}){
 const [name,N]=useState(''),[description,D]=useState(''),[company,C]=useState(''),[message,M]=useState('');
 useEffect(()=>{N(product?.name||'');D(product?.description||'');C(product?.company_info||'');M('')},[product?.id]);
 if(!product) return null;
 async function save(){try{await api(`/products/${product?.id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,description,company_info:company})});M('Saved. Regenerate the ICP before further analysis.');refresh()}catch(e){M(String(e))}}
 return <section><h2>Product and company context</h2><p>Supplied information, distinct from model-generated interpretations.</p><label>Name<input value={name} onChange={e=>N(e.target.value)}/></label><label>Product description<textarea value={description} onChange={e=>D(e.target.value)}/></label><label>Company facts<textarea value={company} onChange={e=>C(e.target.value)}/></label><button disabled={!name.trim()} onClick={save}>Save context</button><p role="status">{message}</p></section>;
}
