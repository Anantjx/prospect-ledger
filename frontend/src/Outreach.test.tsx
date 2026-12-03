// @vitest-environment jsdom
import React from 'react';
import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, waitFor} from '@testing-library/react';
import {Outreach} from './Outreach';
import * as api from './api';
afterEach(()=>{cleanup();vi.restoreAllMocks()});
describe('outreach draft',()=>{
 const drafts=[{id:1,prospect_id:3,subject:'Hello',body:'Original',rationale:'Context',evidence_json:'[]'}];
 it('edits and saves a version to the selected product',async()=>{
  const mock=vi.spyOn(api,'api').mockResolvedValue({}); const refresh=vi.fn();
  render(<Outreach product="2" prospect="3" drafts={drafts} refresh={refresh}/>);
  fireEvent.change(screen.getByLabelText('Message'),{target:{value:'Edited'}});
  fireEvent.click(screen.getByText('Save edited version'));
  await waitFor(()=>expect(mock).toHaveBeenCalledWith('/products/2/drafts/1',expect.objectContaining({method:'PUT',body:expect.stringContaining('Edited')})));
  expect(refresh).toHaveBeenCalled();
 });
 it('clears draft on prospect switch',()=>{
  const {rerender}=render(<Outreach product="2" prospect="3" drafts={drafts} refresh={()=>{}}/>);
  rerender(<Outreach product="2" prospect="4" drafts={drafts} refresh={()=>{}}/>);
  expect(screen.getByText(/Select a prospect with a completed draft/)).toBeTruthy();
 });
 it('shows save failures',async()=>{
  vi.spyOn(api,'api').mockRejectedValue(new Error('save failed'));
  render(<Outreach product="2" prospect="3" drafts={drafts} refresh={()=>{}}/>);
  fireEvent.click(screen.getByText('Save edited version'));
  await waitFor(()=>expect(screen.getByRole('status').textContent).toContain('save failed'));
 });
});
it('copies and exports draft text',async()=>{
 vi.spyOn(api,'api').mockResolvedValue({allowed:true});
 const copy=vi.fn().mockResolvedValue(undefined);
 Object.defineProperty(navigator,'clipboard',{value:{writeText:copy},configurable:true});
 const create=vi.fn().mockReturnValue('blob:test');const revoke=vi.fn();
 Object.defineProperty(URL,'createObjectURL',{value:create,configurable:true});
 Object.defineProperty(URL,'revokeObjectURL',{value:revoke,configurable:true});
 const click=vi.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
 render(<Outreach product="1" prospect="1" drafts={[{id:1,prospect_id:1,subject:'Subject',body:'Body'}]} refresh={()=>{}}/>);
 fireEvent.click(screen.getByText('Copy')); await waitFor(()=>expect(copy).toHaveBeenCalledWith('Subject: Subject\n\nBody'));
 fireEvent.click(screen.getByText('Export text')); await waitFor(()=>expect(create).toHaveBeenCalled());expect(click).toHaveBeenCalled();expect(revoke).toHaveBeenCalledWith('blob:test');
});
