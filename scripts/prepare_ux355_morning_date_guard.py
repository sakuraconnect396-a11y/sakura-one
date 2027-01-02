"""Keep unsaved morning-check entries until the user confirms changing day or folding."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='d01a7eb4e5f3696794f241882c72e24b56d79b75faab2b455ec04ab381e1cfb6':
 raise ValueError('Unexpected UX354 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one("""function appendMorning039(root,team,athlete,own,coach,current){
 const details=document.createElement('details');details.append(scheduleElement037('summary','朝のコンディションチェック'));root.append(details);""","""function appendMorning039(root,team,athlete,own,coach,current){
 const details=document.createElement('details'),heading=scheduleElement037('summary','朝のコンディションチェック');details.append(heading);root.append(details);
 // Only this mounted, authorized self-entry form holds the guard. Do not
 // persist or transfer unsaved health data on a role/account change.
 let draftGuardUx355=null;
 const mayLeaveUx355=()=>{
  const guard=draftGuardUx355;
  if(!guard?.attached())return true;
  if(guard.busy()){
   guard.feedback.textContent='保存結果を確認中です。完了後に操作してください。';return false;
  }
  return !guard.dirty()||confirm('保存していない朝のチェックがあります。入力を破棄して移動しますか？');
 };
 heading.addEventListener('click',event=>{
  if(details.open&&!mayLeaveUx355())event.preventDefault();
 });""")
one("""  const sessionBody=document.createElement('div');sessionBody.textContent='取得中…';content.replaceChildren(sessionBody);""","""  draftGuardUx355=null;
  const sessionBody=document.createElement('div');sessionBody.textContent='取得中…';content.replaceChildren(sessionBody);""")
one("""    const area=document.createElement('div');fields.replaceChildren(area);
    const selected=d.value,active=()=>alive()&&area.isConnected&&d.value===selected;""","""    draftGuardUx355=null;
    const area=document.createElement('div');fields.replaceChildren(area);
    const selected=d.value,active=()=>alive()&&area.isConnected&&d.value===selected;""")
one("""     form.append(shareBox,consentLabel,save,status);area.replaceChildren(form);
     form.onsubmit=async e=>{
      e.preventDefault();if(!alive()||!area.isConnected||save.disabled)return;""","""     status.style.fontSize='.95rem';status.style.overflowWrap='anywhere';
     form.append(shareBox,consentLabel,save);area.replaceChildren(form,status);
     const snapshotUx355=()=>JSON.stringify([...formInputs].map(([key,control])=>[key,control.read(),control.share.value]));
     let initialUx355=snapshotUx355(),busyUx355=false;
     const guardUx355={attached:()=>alive()&&area.isConnected,selected,dirty:()=>snapshotUx355()!==initialUx355,busy:()=>busyUx355,feedback:status};
     draftGuardUx355=guardUx355;
     form.onsubmit=async e=>{
      e.preventDefault();if(!active()||save.disabled||busyUx355)return;""")
one("""      save.disabled=true;
      try{
       await request('/rest/v1/rpc/save_morning_check_039',{method:'POST',body:JSON.stringify({t:team,a:athlete,d:d.value,entries,shares})});""","""      const submittedUx355=snapshotUx355();
      busyUx355=true;d.disabled=true;form.inert=true;save.disabled=true;save.textContent='保存確認中…';
      status.textContent='保存結果を確認中です。';
      try{
       await request('/rest/v1/rpc/save_morning_check_039',{method:'POST',body:JSON.stringify({t:team,a:athlete,d:selected,entries,shares})});""")
one("""        for(const [key,scope] of Object.entries(shares))preferred.set(key,scope);
        status.textContent='保存しました。';""","""        for(const [key,scope] of Object.entries(shares))preferred.set(key,scope);
        initialUx355=submittedUx355;
        status.textContent='保存しました。';""")
one("""      finally{save.disabled=false;}
     };
    }catch(e){failure293(area,draw,active);}
   }
   d.onchange=draw;draw();""","""      finally{
       busyUx355=false;form.inert=false;save.disabled=false;save.textContent='朝のチェックを保存';
       if(draftGuardUx355===guardUx355&&guardUx355.attached())d.disabled=false;
      }
     };
    }catch(e){failure293(area,draw,active);}
   }
   d.onchange=()=>{
    const guard=draftGuardUx355;
    if(guard?.attached()&&d.value===guard.selected)return;
    if(guard?.attached()&&!mayLeaveUx355()){d.value=guard.selected;return;}
    draw();
   };draw();""")
one(""" details.ontoggle=()=>{if(details.open)void loadMorning293();else content.replaceChildren();};""",""" details.ontoggle=()=>{if(details.open)void loadMorning293();else{draftGuardUx355=null;content.replaceChildren();}};""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
