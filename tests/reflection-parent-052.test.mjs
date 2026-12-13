import test from 'node:test';
import assert from 'node:assert/strict';
import {prepareParentSharing as p} from '../reflection-parent-052.mjs';
import {canViewReflection as v} from '../reflection-access-052.mjs';
const a={role:'athlete',active:true,teamId:'t',athleteId:'a'},r={teamId:'t',athleteId:'a',status:'submitted',revision:1},parent={role:'parent',active:true,teamId:'t',linkedAthleteIds:['a']};
test('default private, explicit sharing, withdrawal',()=>{assert.equal(v(parent,r),false);assert.equal(v(parent,{...r,...p(a,r,true)}),true);assert.equal(v(parent,{...r,...p(a,r,false)}),false)});
test('other users and drafts cannot change sharing',()=>{for(const x of [parent,{...a,athleteId:'b'},{...a,teamId:'b'},{...a,active:false}])assert.throws(()=>p(x,r,true));assert.throws(()=>p(a,{...r,status:'draft'},true))});
test('revision required and no implicit consent',()=>{assert.throws(()=>p(a,r));assert.throws(()=>p(a,{...r,revision:0},true));assert.deepEqual(p(a,r,false),{parentShared:false,expectedRevision:1})});
