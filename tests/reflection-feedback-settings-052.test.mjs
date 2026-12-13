import test from 'node:test';
import assert from 'node:assert/strict';
import {canAddFeedback as c} from '../reflection-feedback-settings-052.mjs';
test('feedback defaults off',()=>assert.equal(c('monthly',{}),false));
test('each period independent',()=>{assert.equal(c('annual',{annual:true}),true);assert.equal(c('monthly',{annual:true}),false)});
test('disable and reject invalid settings',()=>{assert.equal(c('camp',{camp:false}),false);assert.throws(()=>c('camp',{camp:'true'}));assert.throws(()=>c('daily',{}))});
