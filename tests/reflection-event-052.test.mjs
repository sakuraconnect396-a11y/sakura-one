import test from 'node:test';
import assert from 'node:assert/strict';
import {reflectionEventTarget as target} from '../reflection-event-052.mjs';
const e={id:'12345678-1234-1234-1234-123456789abc',team_id:'t',event_type:'competition',cancelled:false};
test('competition uses existing event ID',()=>assert.equal(target('competition',e,'t'),e.id));
test('camp uses existing event ID',()=>assert.equal(target('camp',{...e,event_type:'camp'},'t'),e.id));
test('wrong team, type, cancelled or invalid ID rejected',()=>{for(const x of [{...e,team_id:'other'},{...e,event_type:'camp'},{...e,cancelled:true},{...e,id:'bad'}])assert.throws(()=>target('competition',x,'t'))});
