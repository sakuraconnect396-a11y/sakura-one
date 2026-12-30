import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {existsSync} from 'node:fs';
import {resolve} from 'node:path';
const dist=process.env.SAKURA_BETA_DIST;
test('deadline badge never treats confirmed, waived, unknown or invalid invoices as overdue',{skip:!dist},async()=>{
 const module=existsSync(resolve(dist,'parent-fees-268.mjs'))?'parent-fees-268.mjs':'parent-fees-173.mjs';
 const {classifyParentFees}=await import(pathToFileURL(resolve(dist,module)));
 const get=(status,due,amount=10000,today='2026-12-25')=>classifyParentFees([{billing_month:'2026-12-01',payment_status:status,due_date:due,amount,payment_method:'bank'}],today).current[0].deadlineHint;
 assert.equal(get('unpaid','2026-12-25'),'today');
 assert.equal(get('unpaid','2026-12-24'),'past');
 assert.equal(get('unpaid','2026-12-26'),'');
 for (const status of ['paid','waived','unknown'])assert.equal(get(status,'2026-12-24'),'');
 for (const due of [null,undefined,'2026-11-31','2026-02-29'])assert.equal(get('unpaid',due),'');
 for (const amount of [0,null,-1,'invalid'])assert.equal(get('unpaid','2026-12-24',amount),'');
});
