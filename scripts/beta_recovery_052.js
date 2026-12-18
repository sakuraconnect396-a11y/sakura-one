// Inlined only in the origin-pinned beta app. Never attach a URL token to a login.
(()=>{
 const panel=$('recovery84'),send=$('request84'),change=$('change84'),message=$('message84');
 const storeKey='sakura.beta.recovery.pkce',lifetime=60*60*1000;
 const encode=bytes=>btoa(String.fromCharCode(...bytes)).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'');
 const digest=async text=>encode(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))));
 let access='',revision=0;
 function clear(){
  revision++;access='';change.reset();change.hidden=true;send.hidden=false;
  showPassword31(false,$('newToggle84'));
 }
 $('newToggle84').onclick=()=>showPassword31($('newPassword84').type==='password',$('newToggle84'));
 panel.addEventListener('toggle',()=>{if(!panel.open){clear();message.textContent='';}});
 window.addEventListener('pagehide',clear);
 $('login20').addEventListener('submit',()=>{clear();panel.open=false;});
 async function auth(path,data,bearer){
  const response=await fetch(base+'/auth/v1/'+path,{
   method:bearer?'PUT':'POST',cache:'no-store',redirect:'error',
   headers:{apikey:key,'Content-Type':'application/json',...(bearer?{Authorization:'Bearer '+bearer}:{})},
   body:JSON.stringify(data)
  });
  if(!response.ok)throw Error();
  return response.json();
 }
 send.onsubmit=async event=>{
  event.preventDefault();
  const button=send.querySelector('button');
  if(token||button.disabled)return;
  const rev=++revision;
  button.disabled=true;message.textContent='送信中…';
  try{
   const email=$('recoverEmail84').value.trim().toLowerCase();
   const verifier=encode(crypto.getRandomValues(new Uint8Array(32)));
   const challenge=await digest(verifier),owner=await digest(email);
   if(rev!==revision)return;
   localStorage.setItem(storeKey,JSON.stringify({verifier,owner,until:Date.now()+lifetime}));
   await auth('recover?'+new URLSearchParams({redirect_to:location.origin+'/'}),{
    email,code_challenge:challenge,code_challenge_method:'s256'
   });
   if(rev===revision)message.textContent='アドレスが登録されている場合は、再設定メールが届きます。このブラウザで最新のリンクを開いてください。';
  }catch{if(rev===revision)message.textContent='送信できませんでした。ブラウザの保存設定を確認し、時間をおいて再度お試しください。';}
  finally{button.disabled=false;}
 };
 change.onsubmit=async event=>{
  event.preventDefault();
  const button=change.querySelector('button[type=submit]');
  if(!access||token||button.disabled)return;
  button.disabled=true;const rev=revision;
  try{
   await auth('user',{password:$('newPassword84').value},access);
   if(revision!==rev)return;
   clear();message.textContent='パスワードを変更しました。新しいパスワードでログインしてください。';
  }catch{if(revision===rev)message.textContent='変更を確認できませんでした。以前と異なる8文字以上のパスワードを指定してください。期限切れの場合は、閉じてメールを再送してください。';}
  finally{button.disabled=false;}
 };
 async function exchange(code){
  panel.open=true;const rev=++revision;send.hidden=true;message.textContent='リンクを確認中…';
  try{
   const pending=JSON.parse(localStorage.getItem(storeKey));
   if(!pending||!(pending.until>Date.now())||!pending.verifier)throw Error();
   const session=await auth('token?grant_type=pkce',{auth_code:code,code_verifier:pending.verifier});
   if(!session.access_token||await digest(session.user.email.toLowerCase())!==pending.owner)throw Error();
   if(rev!==revision||token)return;
   localStorage.removeItem(storeKey);
   access=session.access_token;change.hidden=false;message.textContent='新しいパスワードを入力してください。';
   $('newPassword84').focus();
  }catch{if(rev===revision){clear();message.textContent='リンクを確認できません。このブラウザから再設定メールをもう一度送信してください。';}}
 }
 try{
  const pending=JSON.parse(localStorage.getItem(storeKey));
  if(pending&&!(pending.until>Date.now()))localStorage.removeItem(storeKey);
 }catch{/* Storage may be unavailable. Keep normal login usable. */}
 const url=new URL(location.href),code=url.searchParams.get('code');
 if(code){
  url.searchParams.delete('code');history.replaceState(null,'',url.pathname+url.search);
  exchange(code);
 }
})();
