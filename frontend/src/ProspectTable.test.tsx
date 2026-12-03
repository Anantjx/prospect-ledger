// @vitest-environment jsdom
import React from 'react';
import {afterEach,it,expect,vi} from 'vitest';
import {render,screen,fireEvent,cleanup} from '@testing-library/react';
import {ProspectTable} from './ProspectTable';
afterEach(cleanup);
it('filters and sorts by current score without elevating stale results',()=>{
 const select=vi.fn();
 render(<ProspectTable prospects={[{id:1,company_name:'Alpha',contact_title:'Director'},{id:2,company_name:'Beta',contact_title:'Manager'}]} scores={[{prospect_id:1,score:10,stale:false},{prospect_id:2,score:99,stale:true}]} onSelect={select}/>);
 fireEvent.change(screen.getByLabelText('Filter'),{target:{value:'scored'}});
 expect(screen.getByText('Alpha')).toBeTruthy();expect(screen.queryByText('Beta')).toBeNull();
 fireEvent.click(screen.getByText('Alpha'));expect(select).toHaveBeenCalledWith('1');
 fireEvent.change(screen.getByLabelText('Search'),{target:{value:'nonexistent'}});
 expect(screen.getByText('No matching prospects.')).toBeTruthy();
});
