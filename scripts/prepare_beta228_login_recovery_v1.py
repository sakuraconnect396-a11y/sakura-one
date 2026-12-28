"""Clarify confirmed-account login and recovery, without accepting callback tokens."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='2719a4066f7bc721d7b244f7d311274c7a79723f3fbc57fb0ad9de5cb3015a11'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
status='<p id="status20" role="status" aria-live="polite"></p>'
assert s.count(status)==1
s=s.replace(status,'')
rep('<button class="primary login-submit31" type="submit">ログイン</button>\n</form>',
    '<button class="primary login-submit31" type="submit">ログイン</button>\n</form>\n'+status+'\n<button class="soft" type="button" id="recoverFromLogin228" hidden>パスワードを再設定する</button>')
rep('</style></head>\n<body>','''</style><style id="loginRecovery228Style">
body:not(.signed-in31) #cloudCard31 #status20:not(:empty){margin:.8rem 0;padding:.7rem;border:1px solid #e2bfd0;border-radius:12px;background:#fff3f8;color:#74264a;overflow-wrap:anywhere;line-height:1.55;font-size:.95rem}
#cloudCard31 #recoverFromLogin228:not([hidden]){width:100%;min-height:48px;margin:0 0 .75rem;box-sizing:border-box;border:1px solid #dcb4c7;border-radius:12px}
#cloudCard31 #recoverFromLogin228[hidden],body.signed-in31 #recoverFromLogin228{display:none!important}
</style></head>
<body>''')
rep("'登録したメールアドレスとパスワードでログインしてください。招待コードは「その他」で入力できます。ログインできない場合はコーチにご相談ください。';",
    "'確認メールのリンクから戻りました。ここはログイン画面です。登録したメールアドレスとパスワードでログインしてください。新規登録は繰り返さず、ログイン後に元の招待URLまたは招待コードで参加してください。';")
rep("<p>招待コードの入力は不要です。初めての方は新規登録、登録済みの方はログインしてください。ログイン後に参加を確認します。</p>",
    "<p>招待コードの入力は不要です。初めての方は新規登録、登録済みの方（メール確認を済ませた方を含む）はログインしてください。ログイン後に参加を確認します。</p>")
rep("let access='',revision=0,accessGeneration217=null;","let access='',revision=0,accessGeneration217=null,recoveryEmail228='';")
rep("revision++;access='';accessGeneration217=null;change.reset();","revision++;access='';accessGeneration217=null;recoveryEmail228='';change.reset();")
rep("$('login20').addEventListener('submit',()=>{clear();panel.open=false;});",
    """$('login20').addEventListener('submit',()=>{clear();panel.open=false;$('recoverFromLogin228').hidden=true;});
 $('recoverFromLogin228').onclick=()=>{
  if(token||$('recoverFromLogin228').hidden)return;
  if(!panel.open)panel.open=true;
  if(!send.hidden){
   const field=$('recoverEmail84');
   if(!field.value.trim())field.value=$('email20').value.trim();
   field.focus({preventScroll:true});panel.scrollIntoView({block:'center'});
  }
 };""")
rep("accessGeneration217=generation217;access=session.access_token;",
    "accessGeneration217=generation217;access=session.access_token;recoveryEmail228=session.user.email;")
rep("clear();message.textContent='パスワードを変更しました。新しいパスワードでログインしてください。';",
    """const email228=recoveryEmail228;
   clear();
   $('email20').value=email228;$('password20').value='';
   message.textContent='パスワードを変更しました。新しいパスワードでログインしてください。';
   const login228=document.createElement('button');login228.type='button';login228.className='soft';login228.textContent='ログイン画面へ';
   login228.onclick=()=>{if(token)return;panel.open=false;$('password20').focus({preventScroll:true});$('login20').scrollIntoView({block:'center'});};
   message.append(document.createElement('br'),login228);""")
rep("const revision=advanceAuthRevision20(),navigation=cloudUserNavigation49;\n  showPassword31(false);",
    "const revision=advanceAuthRevision20(),navigation=cloudUserNavigation49;\n  let authenticated228=false;\n  $('recoverFromLogin228').hidden=true;\n  showPassword31(false);")
rep("if(!token||!account.user?.id)throw new Error('認証情報なし');\n    $('password20').value='';",
    "if(!token||!account.user?.id)throw new Error('認証情報なし');\n    authenticated228=true;\n    $('password20').value='';")
rep("$('status20').textContent=error.isKnownAuthError||error.isAccessError?error.message:'接続できませんでした。通信状態を確認し、再度お試しください。';",
    """$('status20').textContent=authenticated228
      ? 'ログイン認証は成功しましたが、所属情報を確認できませんでした。通信状態を確認してもう一度ログインしてください。'+(error.isAccessError?'改善しない場合はコーチにご相談ください。':'')
      : error.isKnownAuthError||error.isAccessError?error.message:'接続できませんでした。通信状態を確認し、再度お試しください。';
    $('recoverFromLogin228').hidden=authenticated228||error.code!=='invalid_credentials';
    if(!$('recoverFromLogin228').hidden)$('status20').textContent+=' パスワードが分からない場合は再設定できます。新規登録は不要です。';
    const failedRevision228=revision;requestAnimationFrame(()=>{if(failedRevision228===authRevision&&!token)$('status20').scrollIntoView({block:'center'});});""")
rep('<details id="recovery84"><summary>パスワードを忘れた方・コーチの初回設定</summary>',
    '<details id="recovery84"><summary>パスワードを再設定する（初回設定を含む）</summary>')
rep(" if(code){\n  url.searchParams.delete('code');history.replaceState(null,'',url.pathname+url.search);\n  exchange(code);\n }",
    """ if(code){
  url.searchParams.delete('code');history.replaceState(null,'',url.pathname+url.search);
  exchange(code);
 }
 function openRecoveryLink228(){
  if(location.hash!=='#recover')return;
  // This is a public navigation hint only, not an account identifier or credential.
  try{history.replaceState(null,'',location.pathname+location.search);}catch{}
  if(token)return;
  panel.open=true;
  requestAnimationFrame(()=>{if(!token&&panel.open&&!send.hidden){$('recoverEmail84').focus({preventScroll:true});panel.scrollIntoView({block:'center'});}});
 }
 if(!code)openRecoveryLink228();
 window.addEventListener('hashchange',openRecoveryLink228);""")
rep('更新227）','更新228）')
p.write_text(s)
