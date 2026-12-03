// @vitest-environment jsdom
import React from 'react';
import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {App} from './main';
import * as client from './api';
afterEach(()=>{cleanup();vi.restoreAllMocks()});
it('clears old selection and ignores a delayed response after switching products',async()=>{
 let resolveOld:(v:unknown)=>void=()=>{};
 vi.spyOn(client,'api').mockImplementation(async(path)=>{
  if(path==='/products')return [{id:1,name:'Alpha'},{id:2,name:'Beta'}];
  if(path==='/readiness')return {};
  if(path==='/status')return {queue:{queued:0},ollama:{state:'unavailable'}};
  if(path.startsWith('/activity/'))return [];
  if(path==='/products/1/prospects')return new Promise(r=>{resolveOld=r});
  if(path==='/products/2/prospects')return [{id:22,company_name:'Beta prospect'}];
  if(path.endsWith('/intelligence'))return {};
  if(path.endsWith('/pipeline'))return [];
  return [];
 });
 render(<App/>);fireEvent.click(screen.getByText('Prospects'));
 await waitFor(()=>expect(screen.getByText('Alpha')).toBeTruthy());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'1'}});
 await waitFor(()=>expect(resolveOld).not.toBeUndefined());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'2'}});
 await waitFor(()=>expect(screen.getAllByText('Beta prospect')[0]).toBeTruthy());
 resolveOld([{id:11,company_name:'Old prospect'}]);
 await new Promise(r=>setTimeout(r,10));
 expect(screen.queryByText('Old prospect')).toBeNull();
 expect((screen.getByLabelText('Prospect') as HTMLSelectElement).value).toBe('');
});

it('queues the selected product workflow',async()=>{
 const mock=vi.spyOn(client,'api').mockImplementation(async(path,init)=>{
  if(path==='/products')return [{id:1,name:'Alpha'}];
  if(path==='/readiness')return {};
  if(path==='/status')return {queue:{queued:0},ollama:{state:'unavailable'}};
  if(path==='/workflows/profile')return {task_id:1};
  if(path.endsWith('/intelligence'))return {};
  return [];
 });
 render(<App/>);fireEvent.click(screen.getByText('Products'));
 await waitFor(()=>expect(screen.getByText('Alpha')).toBeTruthy());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'1'}});
 fireEvent.click(screen.getByText('Generate business profile'));
 await waitFor(()=>expect(mock).toHaveBeenCalledWith('/workflows/profile',expect.objectContaining({method:'POST',body:expect.stringContaining('"product_id":1')})));
});
