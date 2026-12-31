"""Keep the coach's competition approval worklist after verified decisions."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='f0a9c065e3fcff41e7b91c198e4e8f21c83b9a0b1b6961d2939eb4e4e329ad0f':
 raise ValueError('Unexpected UX346 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:120],x.count(a)))
 x=x.replace(a,b,1)
one('function appendCompetitionList56(root,rows,current,render,initialCount=10){\n if(!rows.length)return ()=>0;', 'function appendCompetitionList56(root,rows,current,render,initialCount=10,restore=null){\n if(!rows.length)return null;')
one(" controls.append(event.wrap,approval.wrap);more.type='button';more.textContent='さらに50件を表示';",""" if(restore?.event){
  if(![...event.select.options].some(o=>o.value===restore.event))event.select.add(new Option(restore.event+'（該当なし）',restore.event));
  event.select.value=restore.event;
 }
 if(restore&&labels.some(([v])=>v===restore.approval))approval.select.value=restore.approval;
 controls.append(event.wrap,approval.wrap);more.type='button';more.textContent='さらに50件を表示';""")
one('const nodes=new Map();let shown=0,maxShown=0,matching=[];\n function update(reset){','const nodes=new Map();let shown=0,matching=[];\n function update(reset,minimum=0){')
one('const end=Math.min(shown+(reset?10:initialCount),matching.length);','const end=Math.min(Math.max(minimum,shown+(reset?10:initialCount)),matching.length);')
one('   maxShown=Math.max(maxShown,i+1);\n','')
one(' update(false);return ()=>maxShown;',''' update(false);
 return {
  snapshot:()=>({event:event.select.value,approval:approval.select.value,count:shown}),
  visible:id=>[...nodes.values()].find(node=>node.dataset.competitionRecord===id&&!node.hidden),
  reveal:id=>{
   if(!current())return null;
   const row=rows.find(r=>r.id===id);if(!row)return null;
   // The user explicitly asks to review this processed record. Only then change
   // the approval filter and extend the visible matching slice if necessary.
   const kind=resultEventGroup191(row.event,row.result_unit);
   if(event.select.value&&event.select.value!==kind)event.select.value=kind;
   if(approval.select.value&&approval.select.value!==row.approval_status)approval.select.value=row.approval_status;
   const subset=rows.filter(r=>(!event.select.value||resultEventGroup191(r.event,r.result_unit)===event.select.value)&&(!approval.select.value||r.approval_status===approval.select.value));
   update(true,subset.findIndex(r=>r.id===id)+1);
   return [...nodes.values()].find(node=>node.dataset.competitionRecord===id&&!node.hidden)||null;
  }
 };''')
one('  const targetIndex=resume?rows.findIndex(row=>row.id===resume.id):-1;let target;\n  const shown=appendCompetitionList56(root,rows,current,row=>{','  const recordList=appendCompetitionList56(root,rows,current,row=>{')
one("   if(row.id===resume?.id){target=card;card.tabIndex=-1;card.setAttribute('role','group');card.setAttribute('aria-label',card.textContent);}", "   if(row.id===resume?.id){card.tabIndex=-1;card.setAttribute('role','group');card.setAttribute('aria-label',card.textContent);}")
one("    loadCompetitionSelection56(notice,{id:row.id,count:shown(),focus:document.activeElement===document.body||card.contains(document.activeElement)});","    loadCompetitionSelection56(notice,{id:row.id,view:recordList.snapshot(),focus:document.activeElement===document.body||card.contains(document.activeElement)});")
one('  },Math.max(10,resume?.count??0,targetIndex+1));','  },Math.max(10,resume?.view?.count??0),resume?.view);')
one("""  if(message){feedback=document.createElement('p');feedback.tabIndex=-1;feedback.setAttribute('role','status');feedback.textContent=message;root.prepend(feedback);}
  restoreFocus(target||feedback);""","""  const target=resume&&recordList?.visible(resume.id);
  if(message){
   feedback=document.createElement('p');feedback.tabIndex=-1;feedback.setAttribute('role','status');feedback.textContent=message;
   if(resume){feedback.style.fontSize='0.9rem';feedback.style.lineHeight='1.45';const filters=root.querySelector('.competition145-filters');if(filters)filters.before(feedback);else root.prepend(feedback);}
   else root.prepend(feedback);
   if(resume&&!target&&rows.some(row=>row.id===resume.id)){
    feedback.append(document.createTextNode(' 絞り込みを維持しました。'));
    const reveal=scheduleButton037('処理した記録を確認',()=>{
     const card=recordList?.reveal(resume.id);
     if(card&&current()){reveal.remove();card.focus();}
    });reveal.className='soft';reveal.style.minHeight='44px';reveal.style.fontSize='0.9rem';reveal.style.lineHeight='1.4';reveal.style.maxWidth='100%';reveal.style.whiteSpace='normal';feedback.after(reveal);
   }
  }
  restoreFocus(target||feedback);""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
