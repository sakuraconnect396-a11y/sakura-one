"""Review-only overlay on the exact manager-candidate index; no deploy."""
from hashlib import sha256
from pathlib import Path
import shutil,sys
ROOT=Path(__file__).resolve().parent.parent
# The preceding manager review overlay is the only accepted input.
ALLOWED={'22db8ef96cfd6ad361b17c919f7b93a76de3f652d0cc0a6da08beb79e365e3fa','1b03eac6e462d251a12d1d964775dffd64269d16203e9ffa02bfc3d2e09d94ca'}
def patch(src,dst):
 raw=src.read_bytes()
 if sha256(raw).hexdigest() not in ALLOWED:raise ValueError('Review exact manager candidate first')
 s=raw.decode()
 def one(old,new):
  nonlocal s
  if s.count(old)!=1:raise ValueError('Unexpected integration anchor '+old[:70])
  s=s.replace(old,new,1)
 one('<div id="account20" hidden>','<div id="account20" hidden><button id="scopedCoachEntry315" type="button" class="primary" hidden>担当コーチ画面</button><section id="scopedCoach315" hidden></section>')
 one('</head>','<link rel="stylesheet" href="./external-scoped-coach-315.css"></head>')
 one('let token=null, editing=null, epoch=0, uid=null, athleteWriteV1=null;','''let token=null, editing=null, epoch=0, uid=null, athleteWriteV1=null;
let scopedCoachGeneration315=0,scopedCoachDispose315=null,scopedCoachEntryState315=null;
function closeScopedCoach315(){
 scopedCoachGeneration315++;scopedCoachDispose315?.dispose();scopedCoachDispose315=null;
 $('account20').removeAttribute('data-scoped-open315');$('scopedCoach315').hidden=true;$('scopedCoach315').replaceChildren();
}
function resetScopedCoach315(){closeScopedCoach315();scopedCoachEntryState315?.pending.clear();scopedCoachEntryState315?.notice.clear();scopedCoachEntryState315?.responsePending.clear();scopedCoachEntryState315?.menuPending.clear();scopedCoachEntryState315?.menuNotice.clear();scopedCoachEntryState315?.editPending.clear();scopedCoachEntryState315?.editNotice.clear();scopedCoachEntryState315=null;$('scopedCoachEntry315').hidden=true;}
function openScopedCoach315(state){
 if(!state||state.session!==token||state.owner!==uid||state.revision!==authRevision)return;
 closeScopedCoach315();const n=scopedCoachGeneration315,root=$('scopedCoach315');
 const active=()=>state.session===token&&state.owner===uid&&state.revision===authRevision&&n===scopedCoachGeneration315&&scopedCoachEntryState315===state;
 if(!active())return;
 root.hidden=false;$('account20').setAttribute('data-scoped-open315','');
 scopedCoachDispose315=state.module.mountScopedCoach315(root,{api:state.api,active,allowReturn:state.allowReturn,initial:state.teams,pending:state.pending,notice:state.notice,responsePending:state.responsePending,menuPending:state.menuPending,menuNotice:state.menuNotice,editPending:state.editPending,editNotice:state.editNotice,onClose:closeScopedCoach315});
}
async function discoverScopedCoach315(rows,staffAllowed,current,session,revision){
 resetScopedCoach315();
 try{
  const module=await import('./external-scoped-coach-315.mjs');if(!current())return false;
  const api=module.scopedCoachApi315({request});const teams=await api.teams();if(!current())return false;
  if(!teams.length)return false;
  const state={module,api,teams,session,owner:uid,revision,pending:new Map(),notice:new Map(),responsePending:new Map(),menuPending:new Map(),menuNotice:new Map(),editPending:new Map(),editNotice:new Map(),allowReturn:rows.length>0||staffAllowed};
  scopedCoachEntryState315=state;const button=$('scopedCoachEntry315');button.hidden=false;button.onclick=()=>openScopedCoach315(state);
  if(!state.allowReturn)openScopedCoach315(state);
  return true;
 }catch(e){if(current())resetScopedCoach315();return false;}
}
document.addEventListener('visibilitychange',()=>{
 if(document.visibilityState==='hidden'&&scopedCoachDispose315){
  // Clear private content before backgrounding. Re-open only via a fresh RPC.
  const state=scopedCoachEntryState315;closeScopedCoach315();
  if(state&&!state.allowReturn){$('account20').setAttribute('data-scoped-open315','');$('scopedCoach315').hidden=false;const b=document.createElement('button');b.type='button';b.textContent='担当情報を再確認';b.onclick=()=>openScopedCoach315(state);$('scopedCoach315').append(b);}
 }
});''')
 one('function reset(){tripPending314.clear();','function reset(){resetScopedCoach315();tripPending314.clear();')
 one('setJoinFirst193(rows.length===0&&staffChecked193&&!staffAllowed);','const scopedCoach=await discoverScopedCoach315(rows,staffAllowed,current,session,revision);if(!current())return false;\n setJoinFirst193(rows.length===0&&staffChecked193&&!staffAllowed&&!scopedCoach);')
 dst.mkdir(parents=True,exist_ok=False);(dst/'index.html').write_text(s)
 for name in ('external-team-manager-315.mjs','external-team-manager-315.css','external-scoped-coach-315.mjs','external-scoped-coach-315.css'):
  shutil.copyfile(ROOT/name,dst/name)
 print('review only',sha256((dst/'index.html').read_bytes()).hexdigest())
if __name__=='__main__':patch(Path(sys.argv[1]),Path(sys.argv[2]))
