"""Unpublished email recovery OTP candidate, requires a verified template and rollout gate.

Only run on isolated dist. Does NOT change auth template, actual Auth, DB or site revision.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest() not in {
 'ce7d213eb6ad679c84b0aaf7ac503234b336bc5e77aa1bfdb3f66938d29b1915',
 '45a5f50c79bfb2f91dd06e8582d2b11b9a977b6df2865ee5e334aaa4f21d0790',
}: raise SystemExit('unknown beta source')
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep('<button class="primary" type="submit">再設定メールを送信</button></form>\n<form id="change84" hidden>',
    '''<button class="primary" type="submit">再設定メールを送信</button></form>
<div id="recoveryOtpCandidate230">
<button class="soft" type="button" id="recoveryOtpToggle230" aria-expanded="false" aria-controls="recoveryOtpForm230">再設定メールに数字の認証コードが届いた方</button>
<form id="recoveryOtpForm230" hidden>
<p class="muted">メールに記載された6桁の再設定用コードを入力してください。リンクを開く必要はありません。コードがないメールは従来のリンクから進めます。</p>
<label>登録メールアドレス<input id="otpEmail230" type="email" autocomplete="email" required></label>
<label>認証コード（6桁）<input id="otpCode230" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required></label>
<button class="primary" type="submit">認証コードを確認する</button>
</form>
</div>
<form id="change84" hidden>''')
rep("const panel=$('recovery84'),send=$('request84'),change=$('change84'),message=$('message84');",
    """const panel=$('recovery84'),send=$('request84'),change=$('change84'),message=$('message84');
 const otpPanel230=$('recoveryOtpCandidate230'),otpForm230=$('recoveryOtpForm230'),otpEmail230=$('otpEmail230'),otpCode230=$('otpCode230');
 let otpBusy230=false;""")
rep("revision++;access='';accessGeneration217=null;recoveryEmail228='';change.reset();change.hidden=true;send.hidden=false;",
    "revision++;access='';accessGeneration217=null;recoveryEmail228='';change.reset();change.hidden=true;send.hidden=false;otpCode230.value='';otpForm230.reset();otpForm230.hidden=true;$('recoveryOtpToggle230').setAttribute('aria-expanded','false');otpPanel230.hidden=false;")
rep("""send.onsubmit=async event=>{
  event.preventDefault();
  const button=send.querySelector('button');
  if(token||button.disabled)return;""",
    """send.onsubmit=async event=>{
  event.preventDefault();
  const button=send.querySelector('button');
  if(token||access||otpBusy230||button.disabled)return;""")
rep("""change.onsubmit=async event=>{""",
    """$('recoveryOtpToggle230').onclick=()=>{
  if(token||access||otpPanel230.hidden||otpBusy230)return;
  otpForm230.hidden=!otpForm230.hidden;
  $('recoveryOtpToggle230').setAttribute('aria-expanded',String(!otpForm230.hidden));
  if(!otpForm230.hidden){
   if(!otpEmail230.value.trim())otpEmail230.value=$('recoverEmail84').value.trim();
  }else otpCode230.value='';
 };
 otpForm230.onsubmit=async event=>{
  event.preventDefault();
  const button=otpForm230.querySelector('button');
  if(token||access||otpBusy230||!panel.open||otpForm230.hidden||send.hidden||send.querySelector('button').disabled)return;
  const email=otpEmail230.value.trim().toLowerCase(),code=otpCode230.value.trim();
  if(!email||!/^[0-9]{6}$/.test(code))return;
  const rev=++revision;
  otpBusy230=true;button.disabled=true;send.querySelector('button').disabled=true;
  otpCode230.value='';message.textContent='認証コードを確認中…';
  try{
   const beforeRaw=localStorage.getItem(storeKey),beforeGeneration=localStorage.getItem(generationKey217),beforeAccepted=localStorage.getItem(acceptedKey229);
   const same230=()=>localStorage.getItem(storeKey)===beforeRaw&&localStorage.getItem(generationKey217)===beforeGeneration&&localStorage.getItem(acceptedKey229)===beforeAccepted;
   const session=await auth('verify',{email,token:code,type:'recovery'});
   // Only a server-verified recovery OTP for the email explicitly entered
   // by the user may expose the password update form. This never signs into
   // the normal app, creates memberships, or adopts the recovery token globally.
   if(rev!==revision||token||!panel.open||otpForm230.hidden)return;
   if(!session?.access_token||typeof session.user?.email!=='string'||session.user.email.trim().toLowerCase()!==email)throw Error();
   if(!same230()){
    clear();message.textContent='別の再設定手続きがあります。最新のメールを確認してください。';return;
   }
   // A code is itself the email-possession proof; no prior browser verifier
   // is required. Use a random, public local generation marker to invalidate
   // the displayed update form if a new request supersedes it.
   const marker=encode(crypto.getRandomValues(new Uint8Array(32)));
   localStorage.setItem(generationKey217,marker);
   localStorage.removeItem(storeKey);
   if(localStorage.getItem(acceptedKey229)===beforeAccepted)localStorage.removeItem(acceptedKey229);
   accessGeneration217=marker;access=session.access_token;recoveryEmail228=session.user.email;
   if(!sameRecovery217()){superseded217();return;}
   send.hidden=true;otpPanel230.hidden=true;otpForm230.hidden=true;$('recoveryOtpToggle230').setAttribute('aria-expanded','false');otpForm230.reset();
   change.hidden=false;message.textContent='新しいパスワードを入力してください。';$('newPassword84').focus();
  }catch(error){
   if(rev!==revision||token)return;
   message.textContent=error.httpStatus229===429
    ? '確認回数の制限に達しました。繰り返さず、時間を置いてください。'
    : '認証コードを確認できません。メールアドレス、最新のコード、期限を確認してください。繰り返し再送しないでください。';
  }finally{otpBusy230=false;button.disabled=false;send.querySelector('button').disabled=false;}
 };
 change.onsubmit=async event=>{""")
rep("panel.open=true;const rev=++revision;send.hidden=true;message.textContent='リンクを確認中…';",
    "panel.open=true;const rev=++revision;send.hidden=true;otpPanel230.hidden=true;otpCode230.value='';message.textContent='リンクを確認中…';")
p.write_text(s)
