"""Exact beta238 -> beta239: retry attachment-connection readiness without closing note text."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'team-notes-238.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='037a55d3c96f122989fd709110403742cac25cc30d941fcb0a517296a8ce4950'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='d6d1dd3505ee64e072c72938f47d30d66f21db40027e4fb477d15526ab190d12'
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b)
h=p.read_text();h=rep(h,'（更新238）','（更新239）');h=rep(h,'./team-notes-238.js?v=221','./team-notes-239.js?v=239')
s=old.read_text()
s=rep(s,"""      invalidated = true;pageEpoch++;
      for(const dispose of imageDisposals)dispose();imageDisposals=[];""","""      invalidated = true;pageEpoch++;imageAttempt++;
      imageRetry239.hidden=true;imageRetry239.disabled=true;imageStatus.hidden=true;
      for(const dispose of imageDisposals)dispose();imageDisposals=[];""")
s=rep(s,"""    const imageStatus=el('p');imageStatus.setAttribute('role','status');imageStatus.className='muted';imageStatus.hidden=true;
    notesArea.insertBefore(imageStatus,shown);""","""    const imageStatus=el('p');imageStatus.setAttribute('role','status');imageStatus.className='muted';imageStatus.hidden=true;
    const imageRetry239=button('画像だけ再読み込み');
    imageRetry239.hidden=true;imageRetry239.disabled=true;
    imageRetry239.style.cssText='width:100%;min-height:44px;box-sizing:border-box';
    notesArea.insertBefore(imageStatus,shown);notesArea.insertBefore(imageRetry239,shown);
    imageRetry239.onclick=()=>{
      if(!notesValid()||parentLoading||imageRetry239.disabled||imageRetry239.hidden||imageReady!==false||!audienceReady||!imageService)return;
      void startImageReadiness(true);
    };""")
s=rep(s,"""    function startImageReadiness(){
      const attempt=++imageAttempt;imageStatus.hidden=false;imageStatus.textContent='画像添付の接続を確認中…（本文は先に表示します）';
      // Never wait for the image API to show text. All later image mounts
      // are bound to this precise team/session and still-visible card.
      Promise.resolve().then(()=>typeof imageService.ready==='function'?imageService.ready():!requireAudience)
        .then(ready=>ready===true&&typeof mountNoteImagesV1==='function',()=>false)
        .then(ready=>{
          if(!notesValid()||attempt!==imageAttempt)return;
          imageReady=ready;imageStatus.hidden=ready;
          imageStatus.textContent=ready?'':'画像添付を確認できません。本文は表示できます。「ノートを更新」で再確認してください。';
          if(ready)for(const entry of imagePanels)mountImagePanel(entry);
        });
    }""","""    async function startImageReadiness(recheck239=false){
      const attempt=++imageAttempt;
      const active=()=>notesValid()&&attempt===imageAttempt&&imageStatus.isConnected;
      imageStatus.hidden=false;imageStatus.textContent='画像添付の接続を確認中…（本文は先に表示します）';
      imageRetry239.disabled=true;imageRetry239.hidden=true;
      // The user is rechecking images, not reloading letters or submitting an
      // upload. Verify current audience capability again before any image request.
      if(recheck239){
        try{await verifyAudience();}
        catch(error){if(active()){invalidateNotes('');retryNotes(error);}return;}
      }
      if(!active())return;
      let ready=false;
      try{ready=(typeof imageService.ready==='function'?await imageService.ready():!requireAudience)===true&&typeof mountNoteImagesV1==='function';}
      catch{/* Keep image controls unavailable until a successful check. */}
      if(!active())return;
      imageReady=ready;imageStatus.hidden=ready;imageRetry239.hidden=ready;imageRetry239.disabled=ready;
      imageStatus.textContent=ready?'':'画像添付を確認できません。本文は表示できます。「画像だけ再読み込み」で再確認してください。';
      if(ready)for(const entry of imagePanels)mountImagePanel(entry);
    }""")
s=rep(s,"""        imagePanels=[];imageReady=null;imageAttempt++;imageStatus.hidden=true;imageStatus.textContent='';""","""        imagePanels=[];imageReady=null;imageAttempt++;imageStatus.hidden=true;imageStatus.textContent='';
        imageRetry239.hidden=true;imageRetry239.disabled=true;""")
s=rep(s,"""        if (audienceReady && imageService && imageReady!==false) {""","""        // Track even cards loaded while readiness was unavailable. They do
        // not mount until a current successful check, and remain scoped per note.
        if (audienceReady && imageService) {""")
(root/'team-notes-239.js').write_text(s);p.write_text(h)
