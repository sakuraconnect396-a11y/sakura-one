import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {metricMatchesEventV2,metricEventKeysV2} from '../drafts/metric-scope-multi-v2.mjs';
const rows=JSON.parse(await readFile(new URL('./metric_scope_multi_v2_cases.json',import.meta.url),'utf8'));
for(const [event,scope,expected] of rows)test(JSON.stringify([event,scope]),()=>assert.equal(metricMatchesEventV2(scope,event),expected));
test('bounded inputs and prototype names',()=>{assert.equal(metricMatchesEventV2(['1500m'],'x'.repeat(1001)+'、1500m'),false);assert.deepEqual(metricEventKeysV2('constructor'),['constructor']);assert.deepEqual(metricEventKeysV2('800m.1500m'),['800m','1500m'])});
