import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const sql=readFileSync(new URL('../drafts/reflection_read_rpc_052.sql',import.meta.url),'utf8');
test('both read endpoints preserve caller RLS',()=>{assert.equal((sql.match(/security invoker set search_path=''/g)||[]).length,2);assert.equal((sql.match(/auth.uid\(\) is not null/g)||[]).length,2);assert.doesNotMatch(sql,/security definer/i)});
test('historical template joins remain team scoped',()=>{assert.equal((sql.match(/t.team_id=r.team_id and t.id=r.template_id/g)||[]).length,2)});
test('history excludes drafts and anonymous execution is revoked',()=>{assert.match(sql,/r.status in \('submitted','memo'\)/);assert.match(sql,/revoke all on function[^\n]+from public,anon,authenticated;/);assert.match(sql,/grant execute on function[^\n]+to authenticated;/)});
