"""Review-only diary privacy state readback; no new permission or mutation."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='45b0d9c470c32f13b1b6db1f2bc2fe556cd19e34924f5fd6a3fe39a23a5983ac':
    raise ValueError('Unexpected UX389 baseline; review integration first')
x=p.read_text()
start=x.index("  let shared=null;\n  async function syncSharing(update){")
end=x.index("  const form=document.createElement('form');",start)
old=x[start:end]
expected="""  let shared=null;
  async function syncSharing(update){
    if(update&&shared===false&&!confirm('過去と今後の練習日誌を、紐づくすべての保護者に公開しますか？'))return;
    change.disabled=true;
    try{
      if(update)await request(shared?grants+filter:grants,shared?{method:'DELETE'}:
        {method:'POST',body:JSON.stringify({team_id:team,athlete_id:athlete.id})});
      if(!current())return;
      const rows=await request(grants+filter+'&select=athlete_id');
      if(!current())return;
      shared=rows.some(r=>r.athlete_id===athlete.id);
      state.textContent=shared?'保護者に公開中':'保護者には非公開';
      change.textContent=shared?'共有を解除する':'保護者に共有する';
    }catch{
      shared=null;state.textContent='共有状態を確認できませんでした。';change.textContent='設定を再確認';
    }finally{change.disabled=false;}
  }
  change.onclick=()=>syncSharing(shared!==null);
  section.addEventListener('toggle',()=>{if(section.open&&!change.disabled)syncSharing(false);});
  queueMicrotask(()=>{if(current())syncSharing(false);else change.disabled=false;});
"""
if old!=expected:raise ValueError('Unexpected diary sharing anchor')
new="""  let shared=null,sharingBusyUx390=false;
  const sharingOwnerUx390=uid,sharingRevisionUx390=authRevision,sharingMembershipUx390=membershipGeneration22;
  const sharingCurrentUx390=()=>current()&&uid===sharingOwnerUx390&&authRevision===sharingRevisionUx390&&membershipGeneration22===sharingMembershipUx390&&athlete.user_id===uid&&athlete.status==='active';
  const sharingFeedbackUx390=scheduleElement037('p');sharingFeedbackUx390.setAttribute('role','status');sharingFeedbackUx390.hidden=true;sharing.append(sharingFeedbackUx390);
  const sharingMessageUx390=message=>{sharingFeedbackUx390.textContent=message;sharingFeedbackUx390.hidden=!message;};
  async function syncSharing(update){
    if(sharingBusyUx390||!sharingCurrentUx390()||(update&&!teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===team)))return;
    if(update&&shared===false&&!confirm('過去と今後の練習日誌を、紐づくすべての保護者に公開しますか？'))return;
    if(!sharingCurrentUx390())return;
    const desired=update?!shared:null;
    sharingBusyUx390=true;change.disabled=true;state.textContent='共有設定を確認中…';sharingMessageUx390('');
    try{
      let uncertain=false;
      if(update){
        try{
          await request(shared?grants+filter:grants,shared?{method:'DELETE'}:
            {method:'POST',body:JSON.stringify({team_id:team,athlete_id:athlete.id})});
        }catch(error){
          if(error?.isAccessError||error?.isKnownAuthError)throw error;
          uncertain=true;
        }
      }
      // A gateway can lose the response after an update. Verify the same
      // authorized setting once, never resend the mutation automatically.
      if(!sharingCurrentUx390())return;
      const rows=await request(grants+filter+'&select=athlete_id');
      if(!sharingCurrentUx390())return;
      if(!Array.isArray(rows)||rows.length>1||rows.some(r=>r?.athlete_id!==athlete.id))throw Error('共有設定の取得結果が一致しません');
      shared=rows.length===1;
      state.textContent=shared?'保護者に公開中':'保護者には非公開';
      change.textContent=shared?'共有を解除する':'保護者に共有する';
      if(update&&shared!==desired)sharingMessageUx390('変更内容は確認できませんでした。現在の共有状態を表示しています。');
      else if(uncertain)sharingMessageUx390('現在の共有状態を確認しました。');
    }catch{
      if(!sharingCurrentUx390())return;
      shared=null;state.textContent='共有状態を確認できませんでした。';change.textContent='設定を再確認';
    }finally{
      sharingBusyUx390=false;if(sharingCurrentUx390())change.disabled=false;
    }
  }
  change.onclick=()=>syncSharing(shared!==null);
  section.addEventListener('toggle',()=>{if(section.open&&!change.disabled)syncSharing(false);});
  queueMicrotask(()=>{if(sharingCurrentUx390())syncSharing(false);});
"""
p.write_text(x[:start]+new+x[end:])
print(sha256(p.read_bytes()).hexdigest())
