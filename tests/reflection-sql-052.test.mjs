import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const sql=readFileSync(new URL('../drafts/reflection_write_internal_052.sql',import.meta.url),'utf8');
test('write draft contains exactly one transaction and routine',()=>{
 assert.equal((sql.match(/^commit;$/gm)||[]).length,1);
 assert.equal((sql.match(/^create function private\.reflection_write_052\(/gm)||[]).length,1);
 assert.equal((sql.match(/\$\$/g)||[]).length,2);
});
test('target regex anchors are intact',()=>{
 const lines=sql.split('\n').filter(l=>l.includes('p_target !~'));
 assert.equal(lines.length,3);
 for(const line of lines)assert.ok(line.includes("$' then raise exception"));
});
test('internal write routine remains unavailable to client roles',()=>{
 assert.match(sql,/security invoker set search_path=''/);
 assert.match(sql,/revoke all on function private\.reflection_write_052\([^\n]+from public,anon,authenticated;/);
});
