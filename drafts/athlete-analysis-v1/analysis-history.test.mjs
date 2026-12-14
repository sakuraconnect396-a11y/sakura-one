import {test} from 'node:test';
import assert from 'node:assert/strict';
import {analysisHistoryRange} from './analysis-history.mjs';
test('short display includes 35 calendar days',()=>assert.deepEqual(analysisHistoryRange('2026-12-14','2026-12-14'),{start:'2026-11-10',end:'2026-12-14'}));
test('long display retains earlier start',()=>assert.deepEqual(analysisHistoryRange('2026-01-01','2026-12-14'),{start:'2026-01-01',end:'2026-12-14'}));
test('invalid range and date rejected',()=>{assert.throws(()=>analysisHistoryRange('2026-02-30','2026-03-01'));assert.throws(()=>analysisHistoryRange('2026-12-15','2026-12-14'));});
