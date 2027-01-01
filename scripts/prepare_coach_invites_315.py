"""Review-only exact overlay after scoped makeup and practice edits."""
from pathlib import Path
from hashlib import sha256
import shutil,sys
ROOT=Path(__file__).resolve().parent.parent
ALLOWED={'b81da0e5428fc1c8b8bcf558af890d7f5e9e80f471df2bad17301d36a375301d','56be46b687c4308d8c63ebb108e30439366b3b90bc2abc1cdfc4954288de3075'}
def patch(src,dst):
 raw=src.read_bytes()
 if sha256(raw).hexdigest() not in ALLOWED:raise ValueError('Review exact makeup and practice-edit candidate first')
 s=raw.decode()
 def one(old,new):
  nonlocal s
  if s.count(old)!=1:raise ValueError('Unexpected integration anchor '+old[:80])
  s=s.replace(old,new,1)
 one('<div id="externalManagerBody315"></div>','<details id="coachInviteManager315" hidden><summary>コーチを招待・管理</summary><div id="coachInviteManagerBody315"></div></details><div id="externalManagerBody315"></div>')
 one('<details id="formerArchiveRehearsalV1" class="item" hidden>','<details id="coachInviteJoin315" class="item" hidden><summary>担当コーチとして参加</summary><div id="coachInviteJoinBody315"></div></details><details id="formerArchiveRehearsalV1" class="item" hidden>')
 one('<summary>新規登録（選手・保護者）</summary>','<summary>新規登録（選手・保護者・コーチ）</summary>')
 one('<form id="register23">','<form id="register23"><label>登録する区分<select id="registerRole315"><option value="family">選手・保護者</option><option value="coach">担当コーチ</option><option value="manager">初代管理者（運営確認用）</option></select></label>')
 one('<label>招待コード<input id="registerInvite34"', '<label><span id="registerInviteLabel315">招待コード</span><input id="registerInvite34"')
 one('function activateIncomingInvite196(code){','''function syncCoachRegister315(){
 const coach=$('registerRole315').value==='coach',manager=$('registerRole315').value==='manager';
 const code=$('registerInvite34');
 code.required=!manager;code.disabled=manager;code.closest('label').hidden=manager;
 if(manager){
  $('betaSignupInvite052').textContent='登録だけではチームは作成されません。メール確認後、運営が代表者の本人確認とチーム発行を行います。';
  $('registrationEmailGuide227').textContent='運営に届け出たご本人のメールアドレスで登録してください。';
  return;
 }
 $('registerInviteLabel315').textContent=coach?'コーチ専用招待コード':'招待コード';
 $('betaSignupInvite052').textContent=coach?'管理者から届いたコーチ専用コードが必要です。登録後のメール確認とログインを済ませ、「担当コーチとして参加」で入力します。':'選手・保護者の初回登録には、それぞれ専用の招待コードが必要です。コーチにお尋ねください。すでに登録済みの方は、上のログインから進めます。';
 $('registrationEmailGuide227').textContent=coach?'招待されたメールアドレスで、ご本人のアカウントを作成してください。':'確認メールを受け取れるメールアドレス（Gmail以外も可）で登録してください。選手と保護者は別々のアカウントです。';
}
$('registerRole315').addEventListener('change',()=>{++inviteIntent213;clearIncomingInvite196();signupInvite34=null;$('registerInvite34').value='';syncCoachRegister315();});
$('register23').addEventListener('reset',()=>queueMicrotask(syncCoachRegister315));
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden'&&$('registerRole315').value==='coach'){++inviteIntent213;$('registerInvite34').value='';}});
function activateIncomingInvite196(code){
 $('registerRole315').value='family';syncCoachRegister315();''')
 one("  const invite=$('registerInvite34').value.trim(),fromLink196=!!incomingInvite196&&incomingInvite196.code===invite,intent213=inviteIntent213;",
 "  const managerMode315=$('registerRole315').value==='manager',coachMode315=$('registerRole315').value==='coach';\n  const invite=$('registerInvite34').value.trim(),fromLink196=!coachMode315&&!!incomingInvite196&&incomingInvite196.code===invite,intent213=inviteIntent213;")
 one("  if(!inviteCodePattern32.test(invite)){","  if(!managerMode315&&(!inviteCodePattern32.test(invite)||(coachMode315&&!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(invite)))){")
 one("    signupInvite34=inviteChanged213?{email:email.toLowerCase(),conflict213:true}:invite?{email:email.toLowerCase(),code:invite,fromLink196}:null;",
 "    signupInvite34=managerMode315||coachMode315?null:(inviteChanged213?{email:email.toLowerCase(),conflict213:true}:invite?{email:email.toLowerCase(),code:invite,fromLink196}:null);")
 one("    if(inviteChanged213)status.textContent+=","    if(managerMode315)status.textContent+=' 運営の本人確認・チーム発行が完了した後にログインしてください。';\n    else if(coachMode315)status.textContent+=' ログイン後、「その他」または「参加手続き」の「担当コーチとして参加」を開き、コーチ専用コードを入力してください。まだチームには参加していません。';\n    else if(inviteChanged213)status.textContent+=")
 one('</head>','<link rel="stylesheet" href="./external-coach-invite-315.css"></head>')
 one('let externalManagerGeneration315=0,externalManagerDispose315=null;', '''let externalManagerGeneration315=0,externalManagerDispose315=null;
let coachInviteManagerDispose315=null,coachInviteManagerGen315=0,coachInviteJoinDispose315=null,coachInviteJoinGen315=0;
function closeCoachInviteManager315(){
 coachInviteManagerGen315++;coachInviteManagerDispose315?.dispose();coachInviteManagerDispose315=null;
 $('coachInviteManager315').open=false;$('coachInviteManagerBody315').replaceChildren();
}
function closeCoachInviteJoin315(){
 coachInviteJoinGen315++;coachInviteJoinDispose315?.dispose();coachInviteJoinDispose315=null;
 $('coachInviteJoin315').open=false;$('coachInviteJoinBody315').replaceChildren();
}
function bindCoachInviteManager315({managerApi,team,active,teamLabel}){
 const panel=$('coachInviteManager315');panel.hidden=false;
 panel.ontoggle=async()=>{
  if(!panel.open){closeCoachInviteManager315();return;}
  const n=++coachInviteManagerGen315;
  const current=()=>active()&&panel.open&&!panel.hidden&&$('externalManager315').open&&n===coachInviteManagerGen315&&document.visibilityState!=='hidden';
  if(!current())return;
  try{const mod=await import('./external-coach-invite-315.mjs');if(!current())return;
   coachInviteManagerDispose315=mod.mountCoachInviteManager315($('coachInviteManagerBody315'),{api:mod.coachInviteManagerApi315({request,team,managerApi,active:current}),active:current,teamLabel,
   onDenied:()=>{closeCoachInviteManager315();panel.hidden=true;},
   onGrantChanged:()=>{if(current())Array.from($('externalManagerBody315').querySelectorAll('button')).find(b=>b.textContent==='最新の担当拠点を確認')?.click();}});
  }catch{if(current())$('coachInviteManagerBody315').textContent='招待画面を読み込めません。開き直してください。';}
 };
}
$('externalManager315').addEventListener('toggle',()=>{if(!$('externalManager315').open)closeCoachInviteManager315();});
$('coachInviteJoin315').addEventListener('toggle',async()=>{
 const panel=$('coachInviteJoin315');
 if(!panel.open){closeCoachInviteJoin315();return;}
 const n=++coachInviteJoinGen315,session=token,owner=uid,rev=authRevision;
 const current=()=>n===coachInviteJoinGen315&&session===token&&owner===uid&&rev===authRevision&&!!uid&&!!token&&
 panel.open&&!panel.hidden&&$('manage45').dataset.cloudTab==='manage'&&document.visibilityState!=='hidden'&&$('status20').dataset.authReady==='true';
 if(!current())return;
 try{const mod=await import('./external-coach-invite-315.mjs');if(!current())return;
  coachInviteJoinDispose315=mod.mountCoachInviteAcceptance315($('coachInviteJoinBody315'),{request,active:current,onAccepted:async team=>{
   // The accept response is never a membership grant. Only real discovery
   // of currently authorized scoped teams may reveal the new coach screen.
   try{if(!await membership22()||session!==token||owner!==uid||rev!==authRevision)return;
    const state=scopedCoachEntryState315;if(state?.teams.some(row=>row.team_id===team)){
     closeCoachInviteJoin315();openScopedCoach315(state);return;
    }
    if(current())$('coachInviteJoinBody315').textContent='参加は確認済みです。担当情報を再確認するため一度ログインし直してください。';
   }catch{if(session===token&&owner===uid&&rev===authRevision&&panel.open&&!panel.hidden)$('coachInviteJoinBody315').textContent='参加は確認済みです。担当情報を再取得するため一度ログインし直してください。';}
  }});
 }catch{if(current())$('coachInviteJoinBody315').textContent='招待画面を読み込めません。開き直してください。';}
});
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden'){closeCoachInviteManager315();closeCoachInviteJoin315();}});
window.addEventListener('pagehide',()=>{closeCoachInviteManager315();closeCoachInviteJoin315();});
''')
 one('function resetExternalManager315(){externalManagerGeneration315++;','function resetExternalManager315(){closeCoachInviteManager315();$(\'coachInviteManager315\').hidden=true;$(\'coachInviteManager315\').ontoggle=null;externalManagerGeneration315++;')
 one('externalManagerDispose315=mountManagerLocations315(body,{api:managerLocationsApi315({request,team,active}),active,teamLabel,onReady:()=>{if(active())details.hidden=false;},onDenied:()=>{resetExternalManager315();}});',
 '''const managerApi=managerLocationsApi315({request,team,active});
 externalManagerDispose315=mountManagerLocations315(body,{api:managerApi,active,teamLabel,onReady:()=>{if(active()){details.hidden=false;bindCoachInviteManager315({managerApi,team,active,teamLabel});}},onDenied:()=>{resetExternalManager315();}});''')
 one('function reset(){resetScopedCoach315();','function reset(){closeCoachInviteJoin315();$(\'coachInviteJoin315\').hidden=true;resetScopedCoach315();')
 one(" const other=tab==='manage',admin=tab==='admin';manage.dataset.cloudTab=tab;", " const other=tab==='manage',admin=tab==='admin';manage.dataset.cloudTab=tab;if(!other)closeCoachInviteJoin315();")
 # The manage tab loop shows this only while signed in. Actual role grant is
 # still independently checked by the server; mixed users may accept invites.
 one(" $('formerArchiveRehearsalV1').hidden=!other||!formerArchiveRehearsalEnabledV1()||formerReadLive141();", " $('coachInviteJoin315').hidden=!other||!token||!uid;\n $('formerArchiveRehearsalV1').hidden=!other||!formerArchiveRehearsalEnabledV1()||formerReadLive141();")
 dst.mkdir(parents=True,exist_ok=False)
 (dst/'index.html').write_text(s)
 for name in ('external-coach-invite-315.mjs','external-coach-invite-315.css','external-team-manager-315.mjs','external-team-manager-315.css','external-scoped-coach-315.mjs','external-scoped-coach-315.css'):
  shutil.copyfile(ROOT/name,dst/name)
 print('review only',sha256((dst/'index.html').read_bytes()).hexdigest())
if __name__=='__main__':patch(Path(sys.argv[1]),Path(sys.argv[2]))
