"""Beta195 -> 196: individual one-time invite URL, same existing invite RPC.
URL fragment only; remove from address immediately, memory only, explicit join.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='cc54106df0cf18669237de43f228f6ff96166ec942b5653f4ba92a679df0b7ce'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新195）','（更新196）')
rep('<form id="login20">','''<section id="inviteWelcome196" hidden aria-labelledby="inviteWelcomeTitle196"><h2 id="inviteWelcomeTitle196">招待URLを受け取りました</h2><p>招待コードの入力は不要です。初めての方は新規登録、登録済みの方はログインしてください。ログイン後に参加を確認します。</p><button type="button" class="primary" id="inviteRegister196">初めての方：新規登録へ</button><button type="button" class="soft" id="inviteLogin196">登録済みの方：ログインへ</button></section>
<form id="login20">''')
rep('<p id="joinStatus22" role="status"></p>','<p id="joinLinkInfo196" hidden>招待URLのコードは入力済みです。現在のアカウントで参加する場合は「参加する」を押してください。</p><p id="joinStatus22" role="status"></p>')
rep('let signupInvite34=null, authRevision=0;','''let signupInvite34=null, authRevision=0;
let incomingInvite196=null;
function clearIncomingInvite196(){
 const prior=incomingInvite196;incomingInvite196=null;$('inviteWelcome196').hidden=true;
 if(prior&&$('registerInvite34').value.trim()===prior.code)$('registerInvite34').value='';
}
function activateIncomingInvite196(code){
 if(!$('account20').hidden&&token){
  if($('status20').dataset.authReady!=='true'){ $('status20').textContent='所属確認中です。完了してから招待URLをもう一度開いてください。';return; }
  applyInviteJoin196(code);return;
 }
 clearIncomingInvite196();signupInvite34=null;
 incomingInvite196={code};$('registerInvite34').value=code;$('inviteWelcome196').hidden=false;
}
function applyInviteJoin196(code){
 if(!token||!inviteCodePattern32.test(code))return false;
 chooseCloudTab49('manage');
 const input=$('code22'),submit=$('join22').querySelector('button');
 if(submit.disabled||$('joinReadback177').dataset.lock==='true'||input.value.trim()&&input.value.trim()!==code){
  $('joinStatus22').textContent='別の参加手続きがあります。先に参加状況を確認するか、入力を確認してから新しい招待URLを開き直してください。';
  $('join22').scrollIntoView({block:'center'});return false;
 }
 clearJoinReadback177();input.value=code;$('joinLinkInfo196').hidden=false;
 $('joinStatus22').textContent='招待URLを確認しました。まだチームには参加していません。';
 $('join22').scrollIntoView({block:'center'});submit.focus({preventScroll:true});return true;
}
function consumeInviteHash196(){
 const hash=location.hash;if(!hash.startsWith('#invite='))return;
 // Fragment not sent to host or in referrer; remove it before use. No token storage.
 try{history.replaceState(null,'',location.pathname+location.search);}catch{return;}
 let code='';try{code=decodeURIComponent(hash.slice('#invite='.length));}catch{}
 if(!inviteCodePattern32.test(code)){
  const status=token?$('joinStatus22'):$('status20');
  if(token)chooseCloudTab49('manage');
  status.textContent='招待URLの形式を確認できません。コーチから届いたURLをもう一度開いてください。';return;
 }
 activateIncomingInvite196(code);
}
$('inviteRegister196').onclick=()=>{
 if(!incomingInvite196||token)return;
 $('signup23').open=true;$('registerEmail23').focus({preventScroll:true});$('signup23').scrollIntoView({block:'start'});
};
$('inviteLogin196').onclick=()=>{
 if(!incomingInvite196||token)return;
 $('email20').focus({preventScroll:true});$('login20').scrollIntoView({block:'start'});
};
$('registerInvite34').addEventListener('input',()=>{
 if(incomingInvite196&&$('registerInvite34').value.trim()!==incomingInvite196.code)clearIncomingInvite196();
});
$('code22').addEventListener('input',()=>{$('joinLinkInfo196').hidden=true;});''')
rep('function reset(){setJoinFirst193(false);','function reset(){clearIncomingInvite196();$(\'joinLinkInfo196\').hidden=true;setJoinFirst193(false);')
rep("""  const email=$('email20').value.trim();
  const revision=advanceAuthRevision20(),navigation=cloudUserNavigation49;""","""  const email=$('email20').value.trim(),linkAtLogin196=incomingInvite196;
  const revision=advanceAuthRevision20(),navigation=cloudUserNavigation49;""")
rep("""    if(session===token&&signupInvite34){
      const signedInEmail=typeof account.user.email==='string'?account.user.email.trim().toLowerCase():'';
      if(signedInEmail&&signupInvite34.email===signedInEmail&&!$('code22').value){
        $('code22').value=signupInvite34.code;
        showHome45(true);
        $('join22').scrollIntoView({block:'center'});
        $('joinStatus22').textContent='招待コードを入力しました。「参加する」を押すとチームに参加できます。';
      }
      signupInvite34=null;
    }""","""    if(session===token&&signupInvite34){
      const pending=signupInvite34,signedInEmail=typeof account.user.email==='string'?account.user.email.trim().toLowerCase():'';
      signupInvite34=null;
      if(signedInEmail&&pending.email===signedInEmail&&!$('code22').value){
        if(pending.fromLink196)applyInviteJoin196(pending.code);
        else{
         $('code22').value=pending.code;
         showHome45(true);
         $('join22').scrollIntoView({block:'center'});
         $('joinStatus22').textContent='招待コードを入力しました。「参加する」を押すとチームに参加できます。';
        }
      }else if(pending.fromLink196){
        chooseCloudTab49('manage');$('joinStatus22').textContent='登録時と異なるアカウントです。正しいアカウントでログインし、招待URLを開き直してください。';
      }
      clearIncomingInvite196();
    }else if(session===token&&linkAtLogin196&&linkAtLogin196===incomingInvite196){
      const code=linkAtLogin196.code;clearIncomingInvite196();applyInviteJoin196(code);
    }else if(session===token&&incomingInvite196){
      clearIncomingInvite196();chooseCloudTab49('manage');$('joinStatus22').textContent='招待URLが変わりました。もう一度、参加したい招待URLを開いてください。';
    }""")
rep("""    reset();
    $('status20').textContent=error.isKnownAuthError""","""    const restoreLink196=incomingInvite196===linkAtLogin196?linkAtLogin196:null;
    reset();
    if(restoreLink196){incomingInvite196=restoreLink196;$('registerInvite34').value=restoreLink196.code;$('inviteWelcome196').hidden=false;}
    $('status20').textContent=error.isKnownAuthError""")
rep("""    if($('code22').value.trim()===code)$('join22').reset();""","""    if($('code22').value.trim()===code)$('join22').reset();
    $('joinLinkInfo196').hidden=true;""")
rep("""  const invite=$('registerInvite34').value.trim();
  if(!inviteCodePattern32.test(invite)){""","""  const invite=$('registerInvite34').value.trim(),fromLink196=!!incomingInvite196&&incomingInvite196.code===invite;
  if(!inviteCodePattern32.test(invite)){""")
rep("""    signupInvite34=invite?{email:email.toLowerCase(),code:invite}:null;
    $('email20').value=email;""","""    signupInvite34=invite?{email:email.toLowerCase(),code:invite,fromLink196}:null;
    clearIncomingInvite196();
    $('email20').value=email;""")
rep("""    if(invite)status.textContent+=' 登録した画面を閉じずに戻ってログインすると、招待コードが自動入力されます。画面を開き直した場合は「その他」で再入力してください。';""","""    if(invite)status.textContent+=fromLink196?' この画面に戻ってログインするか、画面を閉じた場合は受け取った元の招待URLを開き直してください。手入力は不要です。':' 登録した画面を閉じずに戻ってログインすると、招待コードが自動入力されます。画面を開き直した場合は「その他」で再入力してください。';""")
rep("""    const revoke=inviteButton32('招待を取消',async()=>{""","""    // The same server-issued one-use code; no additional issuance, no query parameter.
    const urlField196=document.createElement('input');urlField196.type='text';urlField196.readOnly=true;urlField196.autocomplete='off';urlField196.hidden=true;urlField196.setAttribute('aria-label',invite.label+'用招待URL');
    const copyURL196=inviteButton32('招待URLをコピー',async()=>{
      if(!canCopy()||$('join22').querySelector('button').disabled)return;
      const url=new URL('/',location.origin);url.hash='invite='+encodeURIComponent(invite.code);
      try{await navigator.clipboard.writeText(url.href);if(canCopy())status.textContent=invite.label+'用の招待URLをコピーしました。対象の方に個別でお渡しください。';}
      catch{if(canCopy()){urlField196.value=url.href;urlField196.hidden=false;urlField196.focus({preventScroll:true});urlField196.select();status.textContent='招待URLを選択しました。端末のコピー操作でコピーしてください。';}}
    });copyURL196.setAttribute('aria-label',invite.label+'用招待URLをコピー');
    const revoke=inviteButton32('招待を取消',async()=>{""")
rep("""      group.append(label,copy,revoke);""","""      group.append(label,copy,copyURL196,urlField196,scheduleElement037('small','招待URLは同じコードの有効期限・1回限り・取消が適用されます。対象の方に個別で渡してください。'),revoke);""")
rep("""if(contactDemoEntryV1&&location.protocol==='https:'&&/^[0-9a-f]{8}\\.sakura-one\\.pages\\.dev$/.test(location.hostname))contactDemoEntryV1.hidden=false;""","""if(contactDemoEntryV1&&location.protocol==='https:'&&/^[0-9a-f]{8}\\.sakura-one\\.pages\\.dev$/.test(location.hostname))contactDemoEntryV1.hidden=false;
window.addEventListener('hashchange',consumeInviteHash196);
consumeInviteHash196();""")
rep('</head>','''<style id="inviteURL196Style">
#inviteWelcome196{margin:12px 0;padding:14px;background:#fff0f6;border:1px solid #edbed2;border-radius:14px}
#inviteWelcome196 h2{color:#762049;margin:0}
#inviteWelcome196 button{width:100%;min-height:44px;margin:4px 0}
#inviteWelcome196 p,#joinLinkInfo196{line-height:1.5;overflow-wrap:anywhere}
#joinLinkInfo196{padding:12px;border-radius:10px;background:#fff0f6;color:#762049}
</style></head>''')
p.write_text(s)
