// Exercise the exact legacy candidate's two submit handlers, without a network or accounts.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const html=readFileSync(process.argv[2]+'/index.html','utf8');
assert.equal(createHash('sha256').update(html).digest('hex'),'10bb3f36fddda9b9185fa51195945c351d990d6cc1edc9ef6284d240587e614d');
const code='10000000-0000-4000-8000-000000000007';
function fixture(){
  const fields=new Map(),calls=[],noop=()=>{};
  const $=id=>{
    if(!fields.has(id))fields.set(id,{value:'',dataset:{},append:noop,focus:noop,reset:noop});
    return fields.get(id);
  };
  const state={$,URLSearchParams,authRevision:1,token:null,inviteIntent213:1,
    incomingInvite196:{code},signupInvite34:null,clearIncomingInvite196:noop,
    document:{body:{classList:{contains:()=>false}},createElement:()=>({})},
    request:async(path,opts)=>{calls.push([path,opts.method,JSON.parse(opts.body)]);return {};},
    paused231:()=>false,pauseMail231:noop,showPassword31:noop,clearJoinReadback177:noop,
    joinConfirmed193:false,teamNotesMembership052:[{}],membership22:async()=>true,
    showHome45:noop,showJoinReadback177:noop};
  const pattern=html.match(/^const inviteCodePattern32=.*$/m)[0];
  runInNewContext(pattern,state);
  for(const form of ['register23','join22']){
    const prefix="$('"+form+"').onsubmit=async event=>{";
    const start=html.indexOf(prefix);
    assert.ok(start>=0 && html.lastIndexOf(prefix)===start);
    runInNewContext(html.slice(start,html.indexOf('\n};',start)+3),state);
  }
  $('registerEmail23').value='user@example.invalid';
  $('registerPassword23').value='fixture-only';
  $('registerInvite34').value=code;
  $('code22').value=code;
  const submit=id=>$(id).onsubmit({preventDefault:noop,currentTarget:{querySelector:()=>$(id+'-button'),reset:noop}});
  return {state,calls,submit,$};
}
for(const change of ['normal','changed','stale']){
  const {state,calls,submit,$}=fixture();
  const task=submit('register23');
  if(change==='changed')state.inviteIntent213++;
  if(change==='stale')state.authRevision++;
  await task;
  assert.deepEqual(calls,[['/auth/v1/signup?redirect_to=https%3A%2F%2Fsakuraconnect396-a11y.github.io%2Fsakura-one%2F','POST',{email:'user@example.invalid',password:'fixture-only'}]]);
  if(change==='stale')assert.equal(state.signupInvite34,null);
  if(change==='changed')assert.ok(state.signupInvite34.conflict213 && !state.signupInvite34.code);
  if(change==='normal'){
    assert.equal(state.signupInvite34.code,code);
    assert.match($('registerStatus23').textContent,/確認メール/);
    await submit('join22');
    assert.equal(calls.length,1);
    state.token='fictional';
    await Promise.all([submit('join22'),submit('join22')]);
    assert.equal(calls.length,2);
    assert.deepEqual(calls[1],['/rest/v1/rpc/accept_invite','POST',{p_code:code}]);
    assert.equal(state.joinConfirmed193,true);
  }
}
console.log('PASS legacy registration and explicit invite handlers, changed invitation, stale session, double submit');
