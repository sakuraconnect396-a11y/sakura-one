"""Prepare exact beta186 -> 187 candidate: preserve and resolve a stale unsaved note draft."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])
html=dist/'index.html';old=dist/'team-notes-176.js';new=dist/'team-notes-187.js'
assert hashlib.sha256(html.read_bytes()).hexdigest()=='c83a575937e19a32b10d7ca1b66b0b8b19a643074b1fb44a27f8c6d3fc28ed24'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='ae938a3f4976d4153fc2c89a2747317dcad2fd3f6cec1bb88e583c7a7e4ee0b2'
s=old.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
rep("      const restore=drafts.get(draftKey);","      const restore=drafts.get(draftKey);\n      let staleDraft=restore&&restore.revision!==revision?restore:null;")
rep("""      const fields=[title,body,pin,...(audience?[audience]:[])];
      function syncDraft(){
        if(!notesValid())return;""","""      const fields=[title,body,pin,...(audience?[audience]:[])];
      const prior=el('section');prior.dataset.staleNoteDraft='';
      prior.style.cssText='padding:12px;border:1px solid #ebc7d9;background:#fff3f8;border-radius:12px;overflow-wrap:anywhere';
      const restorePrior=button('前の入力を編集欄に戻す');restorePrior.style.minHeight='44px';
      if(staleDraft){
        form.dataset.restoreDraft='true';
        prior.append(el('h4','保存前の入力（未掲載）'),el('p','別の端末でノートが更新されました。下の編集欄には最新版を表示しています。以前の入力を戻すか、破棄するまで保存できません。'));
        const oldValue=staleDraft.value;
        const oldTitle=el('p','タイトル：'+oldValue.title),oldBody=el('p',oldValue.body);
        oldBody.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere';
        prior.append(el('p','公開先：'+(audiences[oldValue.audience]||'未指定')),el('p','上に固定：'+(oldValue.pinned?'あり':'なし')),oldTitle,el('strong','本文'),oldBody,restorePrior);
        form.prepend(prior);
      }
      function resolveStale(){
        staleDraft=null;prior.remove();
      }
      restorePrior.onclick=()=>{
        if(!notesValid()||!staleDraft||uncertain.has(draftKey)||pendingNotes.has(draftKey)||restorePrior.disabled)return;
        const value=staleDraft.value;
        title.value=value.title;body.value=value.body;pin.checked=value.pinned;
        if(audience)audience.value=value.audience;
        resolveStale();syncUnknown();syncDraft();
        feedback.textContent='前の入力を戻しました。最新版と公開先を確認し、必要な場合だけ変更を保存してください。';
      };
      function syncDraft(){
        if(!notesValid()||staleDraft||uncertain.has(draftKey))return;""")
rep("""        const waiting=uncertain.has(draftKey);
        if(waiting){""","""        const waiting=uncertain.has(draftKey);
        restorePrior.disabled=waiting||pendingNotes.has(draftKey);
        if(waiting){""")
rep("""        }else{
          save.disabled=false;if(archive)archive.disabled=false;
          for(const field of fields)field.disabled=false;
          discard.disabled=false;discard.textContent='未保存の入力を破棄';
        }
      }
      if(restore&&restore.revision!==revision){
        feedback.textContent='別の端末でノートが更新されたため、以前の未保存入力は反映していません。';
        discard.hidden=false;
      }else syncDraft();""","""        }else{
          const locked=Boolean(staleDraft);
          save.disabled=locked;if(archive)archive.disabled=locked;
          for(const field of fields)field.disabled=locked;
          discard.disabled=false;discard.textContent='未保存の入力を破棄';
          if(locked)discard.hidden=false;
        }
      }
      if(staleDraft){
        feedback.textContent='前の入力を戻すか破棄してください。保存済みの内容は変更されていません。';
        discard.hidden=false;
      }else syncDraft();""")
rep("""        drafts.delete(draftKey);uncertain.delete(draftKey);
        fields.forEach""","""        drafts.delete(draftKey);uncertain.delete(draftKey);resolveStale();
        fields.forEach""")
# Guard the handlers too; disabled controls are not the authorization boundary.
rep("""        if(!notesValid()||save.disabled||uncertain.has(draftKey)||pendingNotes.has(draftKey))return;""","""        if(!notesValid()||staleDraft||save.disabled||uncertain.has(draftKey)||pendingNotes.has(draftKey))return;""")
rep("""        if (!notesValid() || save.disabled || uncertain.has(draftKey) || pendingNotes.has(draftKey)) return;""","""        if (!notesValid() || staleDraft || save.disabled || uncertain.has(draftKey) || pendingNotes.has(draftKey)) return;""")
rep("""        event.preventDefault();
        if (!title.value.trim()""","""        event.preventDefault();
        if(!notesValid()||staleDraft||save.disabled||uncertain.has(draftKey)||pendingNotes.has(draftKey))return;
        if (!title.value.trim()""")
rep("""        if (notesValid() && confirm('このノート""","""        if (notesValid() && !staleDraft && !archive.disabled && !uncertain.has(draftKey) && !pendingNotes.has(draftKey) && confirm('このノート""")
new.write_text(s)
h=html.read_text()
assert h.count('（更新186）')==1 and h.count('team-notes-176.js?v=176')==1
html.write_text(h.replace('（更新186）','（更新187）').replace('team-notes-176.js?v=176','team-notes-187.js?v=187'))
