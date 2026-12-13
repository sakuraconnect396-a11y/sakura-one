import test from 'node:test';
import assert from 'node:assert/strict';
import {reflectionDashboard as d,athleteReflectionHistory as h} from '../reflection-dashboard-052.mjs';
const a={id:'a',teamId:'t',active:true,siteIds:['x','y']},b={...a,id:'b',siteIds:['y']},r={id:'r',teamId:'t',athleteId:'a',period:'monthly',targetKey:'2026-12',status:'submitted',submittedAt:'2026-12-12'};
const input={teamId:'t',period:'monthly',targetKey:'2026-12',athletes:[a,a,b,{...a,id:'c',teamId:'other'}],records:[r,{...r,athleteId:'b',status:'draft'}]};
test('deduplicates roster and keeps drafts private',()=>{const x=d(input);assert.equal(x.total,2);assert.equal(x.submitted,1);assert.equal(x.rows[1].recordId,null)});
test('site and status filters',()=>{assert.equal(d({...input,siteId:'x'}).total,1);assert.equal(d({...input,status:'pending'}).rows[0].athleteId,'b')});
test('history excludes other teams athletes and drafts',()=>{assert.deepEqual(h({teamId:'t',athleteId:'a',records:[r,{...r,teamId:'other'},{...r,athleteId:'b'},{...r,status:'draft'}]}),[r])});
