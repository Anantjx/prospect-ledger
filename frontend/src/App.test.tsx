// @vitest-environment jsdom
import React from 'react';
import {afterEach,expect,it,vi} from 'vitest';
import {act,cleanup,fireEvent,render,screen,waitFor,within} from '@testing-library/react';
import {App} from './main';
import * as client from './api';
afterEach(()=>{cleanup();vi.restoreAllMocks()});
it('clears old selection and ignores a delayed response after switching products',async()=>{
 let resolveOld:((v:unknown)=>void)|undefined;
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
 render(<App/>);fireEvent.click(screen.getByRole('button',{name:/^Prospects$/}));
 await waitFor(()=>expect(screen.getByText('Alpha')).toBeTruthy());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'1'}});
 await waitFor(()=>expect(resolveOld).not.toBeUndefined());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'2'}});
 await waitFor(()=>expect(screen.getAllByText('Beta prospect')[0]).toBeTruthy());
 await act(async()=>resolveOld?.([{id:11,company_name:'Old prospect'}]));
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
 render(<App/>);fireEvent.click(screen.getByRole('button',{name:/^Products$/}));
 await waitFor(()=>expect(screen.getByText('Alpha')).toBeTruthy());
 fireEvent.change(screen.getByLabelText('Active product'),{target:{value:'1'}});
 fireEvent.click(screen.getByText('Generate business profile'));
 await waitFor(()=>expect(mock).toHaveBeenCalledWith('/workflows/profile',expect.objectContaining({method:'POST',body:expect.stringContaining('"product_id":1')})));
});

it('offers the product setup action after confirming the workspace is empty', async () => {
  let resolveProducts: (products: unknown) => void = () => {};
  const products = new Promise(resolve => { resolveProducts = resolve; });
  vi.spyOn(client, 'api').mockImplementation(async path => {
    if (path === '/products') return products;
    if (path.startsWith('/activity/')) return [];
    return {};
  });

  render(<App/>);
  expect(screen.queryByRole('button', {name: 'Create a product'})).toBeNull();
  await act(async () => resolveProducts([]));
  fireEvent.click(screen.getByRole('button', {name: 'Create a product'}));
  expect(screen.getByRole('heading', {name: 'Product workspace'})).toBeTruthy();
});

it('shows workspace queue totals and keeps the latest pipeline scoped to the active product', async () => {
  let resolveBeta: (runs: unknown) => void = () => {};
  const betaRuns = new Promise(resolve => { resolveBeta = resolve; });
  vi.spyOn(client, 'api').mockImplementation(async path => {
    if (path === '/products') return [{id: 1, name: 'Alpha'}, {id: 2, name: 'Beta'}];
    if (path === '/status') return {queue: {queued: 1, running: 0, failed: 4}, ollama: {state: 'available'}};
    if (path === '/readiness') return {selected_model: 'qwen3:4b', selected_installed: false};
    if (path === '/products/1/prospects') return [{id: 11, company_name: 'Alpha prospect'}];
    if (path === '/products/1/pipeline') return [{id: 17, status: 'failed', steps: [
      {id: 1, step_name: 'profile', status: 'done'},
      {id: 2, step_name: 'icp', status: 'failed'},
    ]}];
    if (path === '/products/2/pipeline') return betaRuns;
    if (path.endsWith('/intelligence')) return {};
    return [];
  });

  render(<App/>);
  const selection = await screen.findByLabelText('Active product') as HTMLSelectElement;
  expect(screen.getByText('Model missing')).toBeTruthy();
  const failedTasks = screen.getByText('Failed tasks').parentElement!;
  expect(within(failedTasks).getByText('4')).toBeTruthy();

  fireEvent.change(selection, {target: {value: '1'}});
  await screen.findByText('1 of 2 stages completed');
  expect(screen.getByRole('progressbar', {name: 'Completed pipeline stages'})).toBeTruthy();
  expect(screen.getByText('Alpha · Run #17')).toBeTruthy();
  expect(screen.getByRole('button', {name: 'Open intelligence'})).toBeTruthy();

  fireEvent.change(selection, {target: {value: '2'}});
  expect(screen.queryByText('Alpha · Run #17')).toBeNull();
  expect(screen.queryByRole('progressbar')).toBeNull();
  expect(screen.queryByRole('button', {name: 'Add prospects'})).toBeNull();
  await act(async () => resolveBeta([]));
  await screen.findByText('No pipeline runs for this product yet.', {exact: false});

  fireEvent.click(screen.getByRole('button', {name: 'Open activity'}));
  expect(screen.getByRole('heading', {name: 'Local activity'})).toBeTruthy();
  expect((screen.getByLabelText('Active product') as HTMLSelectElement).value).toBe('2');
});

it('saves a prospect review and resets the review board when changing products', async () => {
  let row = {id: 11, company_name: 'Northstar', review_status: 'new', review_notes: ''};
  const updatePath = '/products/1/prospects/11/review';
  const mock = vi.spyOn(client, 'api').mockImplementation(async (path, init) => {
    if (path === '/products') return [{id: 1, name: 'Alpha'}, {id: 2, name: 'Beta'}];
    if (path === '/products/1/prospects') return [row];
    if (path === updatePath) {
      const payload = JSON.parse(String(init?.body));
      row = {...row, review_status: payload.status, review_notes: payload.notes};
      return payload;
    }
    return path === '/readiness' || path === '/status' || path.endsWith('/intelligence') ? {} : [];
  });

  render(<App/>);
  fireEvent.click(screen.getByRole('button', {name: 'Review Board'}));
  await screen.findByRole('option', {name: 'Alpha'});
  fireEvent.change(screen.getByLabelText('Active product'), {target: {value: '1'}});
  fireEvent.click(await screen.findByRole('button', {name: 'Review Northstar'}));
  const review = within(screen.getByRole('form', {name: 'Review Northstar'}));
  fireEvent.change(review.getByLabelText('Review status'), {target: {value: 'shortlisted'}});
  fireEvent.change(review.getByLabelText('Review notes'), {target: {value: 'Qualified after research'}});
  fireEvent.click(review.getByRole('button', {name: 'Save review'}));
  await screen.findByText('Review saved.');
  expect(mock).toHaveBeenCalledWith(updatePath, expect.objectContaining({method: 'PUT', body: JSON.stringify({status: 'shortlisted', notes: 'Qualified after research'})}));
  expect(screen.getByRole('link', {name: 'Export shortlist CSV'}).getAttribute('href')).toBe('/api/products/1/shortlist.csv');

  fireEvent.change(screen.getByLabelText('Active product'), {target: {value: '2'}});
  await screen.findByText('No prospects to review');
  expect(screen.queryByRole('form', {name: 'Review Northstar'})).toBeNull();
  expect(screen.queryByRole('link', {name: 'Export shortlist CSV'})).toBeNull();
});
