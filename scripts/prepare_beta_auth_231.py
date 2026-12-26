"""Build from exactly Sites revision 231. No API calls or live settings changes."""
from pathlib import Path
import hashlib, subprocess, sys, tempfile

page = Path(sys.argv[1]) / 'index.html'
if hashlib.sha256(page.read_bytes()).hexdigest() != '45a5f50c79bfb2f91dd06e8582d2b11b9a977b6df2865ee5e334aaa4f21d0790':
    raise SystemExit('Expected unchanged beta 231')
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / page.name
    copy.write_bytes(page.read_bytes())
    subprocess.run([sys.executable, Path(__file__).with_name('prepare_recovery_otp_candidate_v1.py'), tmp], check=True)
    html = copy.read_text()

def replace(before, after):
    global html
    if html.count(before) != 1:
        raise ValueError(before)
    html = html.replace(before, after)

replace('更新231）', '更新231・認証修正1）')
replace('<button class="soft" type="button" id="recoverFromLogin228"',
        '''<button class="soft" type="button" hidden id="confirmAgain231">入力したメールに登録確認を再送する</button>
<button class="soft" type="button" id="recoverFromLogin228"''')
replace('let signupInvite34=null, authRevision=0;', '''let signupInvite34=null, authRevision=0;
// Only deadlines cross tabs. Never save an address, password, invite or session.
const mailWait231='送信制限中です。受信済みメールを確認し、時間をおいてください。自動再送はしません。';
const deadlines231=new Map();
function pauseMail231(kind,seconds=60){
 const key='sakura.beta.mail.'+kind;
 const end=Date.now()+1000*Math.min(86400,Math.max(60,seconds||60));
 deadlines231.set(key,end);
 try{localStorage.setItem(key,String(Math.max(end,Number(localStorage.getItem(key))||0)));}catch{}
}
function paused231(kind){
 const key='sakura.beta.mail.'+kind;
 let end=deadlines231.get(key)||0;
 try{end=Math.max(end,Number(localStorage.getItem(key))||0);}catch{}
 return end>Date.now();
}
function checkLimit231(response){
 if(response.status!==429)return;
 const retry=response.headers.get('Retry-After');
 pauseMail231('limit',Number(retry)||(Date.parse(retry)-Date.now())/1000);
}
const resend231=$('confirmAgain231');
$('email20').addEventListener('input',()=>{resend231.hidden=true;});
resend231.onclick=async()=>{
 const field=$('email20'),email=field.value.trim(),rev=authRevision;
 if(token||resend231.disabled||resend231.hidden||!email||!field.reportValidity())return;
 const status=$('status20');
 if(paused231('limit')||paused231('signup')){status.textContent=mailWait231;return;}
 resend231.disabled=true;
 pauseMail231('signup');
 const current=()=>rev===authRevision&&!token&&!resend231.hidden&&field.value.trim()===email;
 try{
  await request('/auth/v1/resend?'+new URLSearchParams({redirect_to:location.origin+'/'}),
    {method:'POST',body:JSON.stringify({type:'signup',email})});
  if(current())status.textContent='確認メールが届いたらリンクを開き、この画面でログインしてください。参加には元の招待が必要です。';
 }catch(error){
  if(current())status.textContent=paused231('limit')?mailWait231:'再送を確認できません。受信箱と通信状態を確認し、続けて送信しないでください。';
 }finally{resend231.disabled=false;}
};''')
replace('    let code,missingSiblingDiscountColumn=false;',"""    if(path.startsWith('/auth/v1/signup')||path.startsWith('/auth/v1/resend'))checkLimit231(response);
    let code,missingSiblingDiscountColumn=false;""")
replace('    const error=new Error(\n      code===',"""    if(response.status===429&&path.startsWith('/auth/v1/')){
      code='auth_limit';
      messages.auth_limit=path.startsWith('/auth/v1/token')?'ログインの試行回数が上限に達しました。時間をおいてください。':mailWait231;
    }
    const error=new Error(
      code===""")
replace('  if(!response.ok){const error=Error();error.httpStatus229',"""  if(path.startsWith('recover?'))checkLimit231(response);
  if(!response.ok){const error=Error();error.httpStatus229""")
replace('  const rev=++revision;\n  button.disabled=true;message.textContent=',"""  if(paused231('limit')){message.textContent=mailWait231;return;}
  const rev=++revision;
  button.disabled=true;message.textContent=""")
replace("  status.textContent='登録手続き中…';", """  if(paused231('limit')||paused231('signup')){
    button.disabled=false;status.textContent=mailWait231;return;
  }
  pauseMail231('signup');
  status.textContent='登録手続き中…';""")
replace("  let authenticated228=false;", "  resend231.hidden=true;\n  let authenticated228=false;")
replace("    $('recoverFromLogin228').hidden=authenticated228", """    resend231.hidden=authenticated228||error.code!=='email_not_confirmed'||$('email20').value.trim()!==email;
    $('recoverFromLogin228').hidden=authenticated228""")
replace("function reset(){attendanceBusy199", "function reset(){resend231.hidden=true;attendanceBusy199")
page.write_text(html)
