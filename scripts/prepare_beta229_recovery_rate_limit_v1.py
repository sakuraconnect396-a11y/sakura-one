"""Protect the last accepted recovery request against repeated submissions and explicit 429."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e36b5401ca77ae0de5a42364f4b868248e9962ada7df194c74c30bf460d14f3d'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("const generationKey217='sakura.beta.recovery.generation';",
    """const generationKey217='sakura.beta.recovery.generation';
 // Only a public challenge and accepted-at time; no email, account ID,
 // verifier, recovery code, password or session token is added here.
 const acceptedKey229='sakura.beta.recovery.accepted',recent229=60*1000;
 function parsed229(raw){try{return JSON.parse(raw);}catch{return null;}}""")
rep("if(!response.ok)throw Error();\n  return response.json();",
    "if(!response.ok){const error=Error();error.httpStatus229=response.status;throw error;}\n  return response.json();")
rep("""const rev=++revision;
  button.disabled=true;message.textContent='送信中…';
  try{
   const email=$('recoverEmail84').value.trim().toLowerCase();
   const verifier=encode(crypto.getRandomValues(new Uint8Array(32)));
   const challenge=await digest(verifier),owner=await digest(email);
   if(rev!==revision)return;
   localStorage.setItem(generationKey217,challenge);
   localStorage.setItem(storeKey,JSON.stringify({verifier,owner,until:Date.now()+lifetime}));
   await auth('recover?'+new URLSearchParams({redirect_to:location.origin+'/'}),{
    email,code_challenge:challenge,code_challenge_method:'s256'
   });
   if(rev===revision)message.textContent='アドレスが登録されている場合は、再設定メールが届きます。このブラウザで最新のリンクを開いてください。';
  }catch{if(rev===revision)message.textContent='送信できませんでした。ブラウザの保存設定を確認し、時間をおいて再度お試しください。';}
  finally{button.disabled=false;}""",
    """const rev=++revision;
  button.disabled=true;message.textContent='送信中…';
  let previous229=null,attempt229=null;
  const sameAttempt229=()=>attempt229&&localStorage.getItem(storeKey)===attempt229.raw&&localStorage.getItem(generationKey217)===attempt229.challenge;
  try{
   const email=$('recoverEmail84').value.trim().toLowerCase();
   const verifier=encode(crypto.getRandomValues(new Uint8Array(32)));
   const challenge=await digest(verifier),owner=await digest(email);
   if(rev!==revision||token)return;
   const priorRaw=localStorage.getItem(storeKey),priorGeneration=localStorage.getItem(generationKey217),priorAccepted=localStorage.getItem(acceptedKey229);
   const prior=parsed229(priorRaw),accepted=parsed229(priorAccepted);
   if(prior?.owner===owner&&typeof prior.verifier==='string'&&prior.until>Date.now()&&priorGeneration&&accepted?.challenge===priorGeneration&&Number.isFinite(accepted.at)&&accepted.at<=Date.now()&&await digest(prior.verifier)===priorGeneration){
    previous229={raw:priorRaw,generation:priorGeneration,accepted:priorAccepted,until:prior.until,at:accepted.at};
   }
   if(rev!==revision||token)return;
   // A different tab may have started or consumed a recovery while hashing.
   if(localStorage.getItem(storeKey)!==priorRaw||localStorage.getItem(generationKey217)!==priorGeneration||localStorage.getItem(acceptedKey229)!==priorAccepted){
    message.textContent='別の再設定手続きがあるか、状態が変わりました。最新のメールを確認してください。';return;
   }
   if(previous229&&Date.now()-previous229.at<recent229){
    message.textContent='再設定メールの送信手続きは受付済みです。連続送信せず、このブラウザで届いた最新のリンクを開いてください。';return;
   }
   attempt229={challenge,raw:JSON.stringify({verifier,owner,until:Date.now()+lifetime})};
   localStorage.setItem(generationKey217,challenge);
   localStorage.setItem(storeKey,attempt229.raw);
   await auth('recover?'+new URLSearchParams({redirect_to:location.origin+'/'}),{
    email,code_challenge:challenge,code_challenge_method:'s256'
   });
   if(rev!==revision||token)return;
   try{if(sameAttempt229())localStorage.setItem(acceptedKey229,JSON.stringify({challenge,at:Date.now()}));}catch{}
   message.textContent='アドレスが登録されている場合は、再設定メールが届きます。連続送信せず、このブラウザで最新のリンクを開いてください。';
  }catch(error){
   if(rev!==revision||token)return;
   if(error.httpStatus229===429){
    let restored229=false;
    // Only an explicit server rate-limit rejection may restore the same
    // account's previously accepted, unexpired pending verifier. Never
    // restore on an ambiguous network error, another user's request,
    // or if a newer tab has replaced or consumed this exact attempt.
    try{
     if(sameAttempt229()){
      if(previous229&&previous229.until>Date.now()&&localStorage.getItem(acceptedKey229)===previous229.accepted){
       localStorage.setItem(generationKey217,previous229.generation);
       localStorage.setItem(storeKey,previous229.raw);
       restored229=true;
      }else localStorage.removeItem(storeKey);
     }
    }catch{}
    message.textContent=restored229
     ? '送信制限中です。直前に受付済みの再設定手続きは保持しています。このブラウザで最新の受信メールを確認し、続けて再送しないでください。'
     : '送信制限中です。メールを連続送信せず時間をおいてください。既に届いたリンクは送信を依頼したブラウザで確認し、開けない場合はコーチにご相談ください。';
   }else message.textContent='送信を確認できませんでした。通信やブラウザの保存設定を確認してください。結果が分からないまま再送を繰り返さないでください。';
  }
  finally{button.disabled=false;}""")
rep("localStorage.removeItem(storeKey);\n   accessGeneration217=generation217;access=session.access_token;recoveryEmail228=session.user.email;",
    """localStorage.removeItem(storeKey);
   try{if(parsed229(localStorage.getItem(acceptedKey229))?.challenge===generation217)localStorage.removeItem(acceptedKey229);}catch{}
   accessGeneration217=generation217;access=session.access_token;recoveryEmail228=session.user.email;""")
rep("リンクを確認できません。このブラウザから再設定メールをもう一度送信してください。",
    "リンクを確認できません。再設定メールを送信したブラウザ（Safariなど）で最新のリンクを開いてください。使用済み・期限切れや別ブラウザでは確認できないことがあります。再送は繰り返さないでください。")
rep("確認リンクを使えませんでした。新しい確認メールが届いていたら、そちらを開いてください。すでに確認済みならログインできます。入れない場合はチームのコーチにご相談ください。",
    "確認リンクを使えませんでした。使用済み・期限切れの場合があります。メール認証済みの方は新規登録せずログインしてください。パスワード再設定の場合は、送信したブラウザで最新のメールを開いてください。再送を繰り返さず、必要な場合はコーチにご相談ください。")
rep('更新228）','更新229）')
p.write_text(s)
