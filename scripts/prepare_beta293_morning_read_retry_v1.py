"""Exact beta292 (beta291 normal UI + isolated joint demo): scoped morning read retry."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d1821cbbf85e462b74db4c94165add552be8a813ca130a6de683d9856c3fc181'
x=p.read_text()
start=x.index('function appendMorning039(');end=x.index('function trainingToday039()',start)
part=x[start:end]
def rep(a,b):
 global part
 assert part.count(a)==1,(a[:100],part.count(a))
 part=part.replace(a,b)
rep(""" details.ontoggle=async()=>{
  if(!details.open)return;
  content.textContent='取得中…';const sessionBody=document.createElement('div');content.replaceChildren(sessionBody);
  const alive=()=>current()&&sessionBody.isConnected&&details.open;
  try{""",""" async function loadMorning293(){
  if(!current()||!details.open)return;
  const sessionBody=document.createElement('div');sessionBody.textContent='取得中…';content.replaceChildren(sessionBody);
  const alive=()=>current()&&sessionBody.isConnected&&details.open;
  const failure293=(target,retry,active)=>{
   if(!active())return;
   const message=scheduleElement037('p','記録を取得できませんでした。');message.setAttribute('role','status');
   const button=scheduleButton037('記録を再取得',()=>{if(active())retry();});button.className='soft';button.style.minHeight='44px';
   target.replaceChildren(message,button);
  };
  try{""")
rep("""    renderWellnessValues039(sessionBody,await morningRead039(team,athlete,{recorded_on:'gte.'+shiftDay039(trainingToday039(),-27)}));return;""","""    const rows=await morningRead039(team,athlete,{recorded_on:'gte.'+shiftDay039(trainingToday039(),-27)});
    if(alive())renderWellnessValues039(sessionBody,rows);return;""")
rep("""    const area=document.createElement('div');fields.replaceChildren(area);area.textContent='取得中…';
    try{
     const rows=await morningRead039(team,athlete,{recorded_on:'eq.'+d.value});
     if(!alive()||!area.isConnected)return;""","""    if(!alive())return;
    const area=document.createElement('div');fields.replaceChildren(area);
    const selected=d.value,active=()=>alive()&&area.isConnected&&d.value===selected;
    if(!selected||selected>d.max){area.textContent='記録日を選択してください。';return;}
    area.textContent='取得中…';
    try{
     const rows=await morningRead039(team,athlete,{recorded_on:'eq.'+selected});
     if(!active())return;""")
rep("""    }catch(e){if(alive()&&area.isConnected)area.textContent='記録を取得できませんでした。';}
   }
   d.onchange=draw;draw();
  }catch(e){if(alive())sessionBody.textContent='記録を取得できませんでした。';}
 };""","""    }catch(e){failure293(area,draw,active);}
   }
   d.onchange=draw;draw();
  }catch(e){failure293(sessionBody,loadMorning293,alive);}
 }
 details.ontoggle=()=>{if(details.open)void loadMorning293();else content.replaceChildren();};""")
x=x[:start]+part+x[end:]
assert x.count('更新291')==1
p.write_text(x.replace('更新291','更新293'))
