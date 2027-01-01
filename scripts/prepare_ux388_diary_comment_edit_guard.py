"""Review only: protect edits of an existing diary comment, without new data writes."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='ce3f8b03bca0651cce0476cc24570f988c5788bd9c9f0b23e5fdb186c2fa8556':
    raise ValueError('Unexpected UX387 baseline; review integration first')
x=p.read_text()
start=x.index('function appendFeedback040(')
end=x.index('function appendStaffPermissions040(',start)
s=x[start:end]
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected diary-comment edit anchor')
    s=s.replace(old,new)
patch(" const draftForm226=()=>body.querySelector('[data-member-reply226]');", """ // Diary history has two separate composer paths: a new comment and
 // editing one's existing comment. The latter previously had no close guard.
 const diaryEditUx388=!!optionalCoach||memberReply226;
 const editFormUx388=()=>diaryEditUx388?body.querySelector('[data-comment-edit-ux388]'):null;
 const editHintUx388=()=>{const hint=editFormUx388()?.querySelector('[data-edit-hint-ux388]');if(hint)hint.textContent='編集中のコメントがあります。保存するか編集を取り消してください。';};
 panel.querySelector(':scope>summary').addEventListener('click',e=>{
  if(panel.open&&current()&&replyScope226()&&editFormUx388()){e.preventDefault();editHintUx388();}
 });
 const draftForm226=()=>body.querySelector('[data-member-reply226]');""")
patch(" async function load(){\n  if(memberReply226", """ async function load(){
  if(editFormUx388()){editHintUx388();return;}
  if(memberReply226""")
patch("      read.disabled=true;\n      try{await developmentWrite038", """      if(editFormUx388()){editHintUx388();return;}
      read.disabled=true;
      try{await developmentWrite038""")
patch("""     if(card.querySelector('form'))return;
     const form=developmentForm038(card,[['body','編集するコメント','textarea',true,0,2000]],async raw=>{
      const result=await rowWrite039('staff_feedback_040',{...filters,id:'eq.'+row.id},{body:raw.body.trim()},'PATCH');
      if(result?.length!==1)throw Error();if(active())load();
     });
     form.elements.body.value=row.body;""", """     if(card.querySelector('form'))return;
     if(diaryEditUx388){
      if(!active()||editFormUx388()){editHintUx388();return;}
      if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;
     }
     let releaseComposerUx388=()=>{};
     const form=developmentForm038(card,[['body','編集するコメント','textarea',true,0,2000]],async raw=>{
      if(diaryEditUx388&&(!active()||!form.isConnected||!raw.body.trim()))return;
      if(diaryEditUx388){input.disabled=true;cancel.disabled=true;}
      try{
       const result=await rowWrite039('staff_feedback_040',{...filters,id:'eq.'+row.id},{body:raw.body.trim()},'PATCH');
       if(result?.length!==1)throw Error();
       if(diaryEditUx388&&form.isConnected&&replyScope226()){form.remove();releaseComposerUx388();changed226();}
       if(active())load();
      }finally{if(diaryEditUx388){input.disabled=false;cancel.disabled=false;}}
     });
     const input=form.elements.body;input.value=row.body;
     if(diaryEditUx388){
      // A second reply cannot start while editing the first one: otherwise
      // a successful edit's list reload could erase that second input.
      const controls=[...(draftForm226()?.querySelectorAll('input,textarea,button')||[])].map(node=>[node,node.disabled]);
      for(const [node] of controls)node.disabled=true;
      releaseComposerUx388=()=>{for(const [node,disabled] of controls)node.disabled=disabled;};
      form.dataset.commentEditUx388='';
      if(optionalCoach)form.dataset.coachCommentV1='';
      const cancelButton=scheduleElement037('button','編集を取り消す');cancelButton.type='button';cancelButton.className='soft';
      const editHint=scheduleElement037('p');editHint.dataset.editHintUx388='';editHint.setAttribute('role','status');
      form.append(cancelButton,editHint);form.cancelEditUx388=cancelButton;
      cancelButton.onclick=()=>{
       if(!active()||!form.isConnected||form.querySelector('button[type=submit]').disabled)return;
       if(input.value!==row.body&&!confirm('未保存のコメント編集を取り消しますか？'))return;
       form.remove();releaseComposerUx388();changed226();
      };
      changed226();
     }
     const cancel=form.cancelEditUx388;""")
patch("      e.preventDefault();if(!active()||busy||pending||!input.value.trim())return;", """      e.preventDefault();if(editFormUx388()){editHintUx388();return;}if(!active()||busy||pending||!input.value.trim())return;""")
patch("    const showWrite=()=>composer.append(scheduleButton037('コメントを書く',()=>{composer.replaceChildren();addComposer();}));","    const showWrite=()=>composer.append(scheduleButton037('コメントを書く',()=>{if(editFormUx388()){editHintUx388();return;}composer.replaceChildren();addComposer();}));")
patch(" panel.ontoggle=()=>{if(optionalCoach", " panel.ontoggle=()=>{if(editFormUx388()&&current()&&replyScope226())return;if(optionalCoach")
p.write_text(x[:start]+s+x[end:])
print(sha256(p.read_bytes()).hexdigest())
