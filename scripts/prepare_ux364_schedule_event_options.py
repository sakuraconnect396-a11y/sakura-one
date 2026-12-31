"""Review only: use already-supported profile event choices in schedule UI."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='da10e1fcffda6e70c259a4bad735af23bd4a4cdfb1e732c791c20732408434d5':
 raise ValueError('Unexpected UX363 baseline')
s=raw.decode()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous schedule event anchor: '+old[:60])
 s=s.replace(old,new,1)
replace('.raceChoices040>div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,128px),1fr));gap:4px 14px}', '''.raceChoices040>div,.raceChoices040 .raceOptionsUx364{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,max(128px,6rem)),1fr));gap:4px 14px}
.raceChoices040 .raceExtraUx364{margin:6px 0;min-width:0}
.raceChoices040 .raceExtraUx364 summary{min-height:44px;align-content:center;font-size:.95rem;line-height:1.4;overflow-wrap:anywhere}
.raceChoices040 label{min-height:44px;font-size:.95rem;line-height:1.4;overflow-wrap:anywhere}
.raceChoices040 .raceExtraUx364:not([open])>details,.raceChoices040 .raceExtraUx364 details:not([open])>.raceOptionsUx364{display:none}
.raceChoices040 input[type=checkbox]{width:24px;height:24px;flex:none}
.raceChoices040 .raceExtraUx364 h4{margin:8px 0 0;font-size:.95rem}''')
replace(""" const legacy=prior.some(v=>!raceEvents040.includes(v));
 const values=legacy?[...raceEvents040,initial]:raceEvents040;
 box.append(scheduleElement037('legend',onFilter?'種目（複数選択・未選択ですべて）':'出場種目（複数選択可）'),grid);
 for(const value of values){
  const input=document.createElement('input');input.type='checkbox';input.value=value;
  input.defaultChecked=legacy?value===initial:prior.includes(value);
  const label=scheduleElement037('label',value);label.append(input);grid.append(label);inputs.push(input);
 }
 if(onFilter){
  grid.onchange=onFilter;
  box.append(scheduleButton037('種目をすべて解除',()=>{for(const i of inputs)i.checked=false;onFilter();}));
 }
 return {box,selected,get value(){return inputs.every(i=>i.checked===i.defaultChecked)?initial:selected().join('、');}};""", """ // Preserve the familiar eight primary choices; the rest are not new
 // event types, but the catalog already used by the athlete profile.
 const groupsUx364=athleteEventGroups157.map(([name,items])=>[name,items.filter(v=>!raceEvents040.includes(v))]).filter(([,items])=>items.length);
 const knownUx364=new Set([...raceEvents040,...groupsUx364.flatMap(([,items])=>items)]);
 const legacy=prior.some(v=>!knownUx364.has(v));
 const values=legacy?[...raceEvents040,initial]:raceEvents040;
 const extra=scheduleElement037('details'),extraTitle=scheduleElement037('summary');
 extra.className='raceExtraUx364';extra.append(extraTitle);
 const status=scheduleElement037('p');status.setAttribute('role','status');status.style.cssText='font-size:.95rem;overflow-wrap:anywhere';status.hidden=true;
 const syncExtraUx364=()=>{
  const count=selected().filter(v=>knownUx364.has(v)&&!raceEvents040.includes(v)).length;
  extraTitle.textContent='短距離・その他の種目'+(count?'（'+count+'種目選択中）':'');
  if(!count&&inputs.every(i=>i.checked===i.defaultChecked))status.hidden=true;
 };
 box.append(scheduleElement037('legend',onFilter?'種目（複数選択・未選択ですべて）':'出場種目（複数選択可）'),grid,extra,status);
 function option(value,target){
  const input=document.createElement('input');input.type='checkbox';input.value=value;
  input.defaultChecked=legacy?value===initial:prior.includes(value);
  const label=scheduleElement037('label',value);label.append(input);target.append(label);inputs.push(input);
 }
 for(const value of values)option(value,grid);
 for(const [name,items] of groupsUx364){
  const part=scheduleElement037('details'),heading=scheduleElement037('summary',name),options=scheduleElement037('div');
  options.className='raceOptionsUx364';part.append(heading,options);extra.append(part);
  for(const value of items)option(value,options);
  part.open=name==='短距離'||(!legacy&&items.some(v=>prior.includes(v)));
 }
 extra.open=!legacy&&prior.some(v=>knownUx364.has(v)&&!raceEvents040.includes(v));
 box.addEventListener('change',e=>{
  if(!inputs.includes(e.target))return;
  // Keep the database's existing 120-character competition discipline limit.
  // Dashboard filtering is not persisted and has no such limit.
  if(!onFilter&&[...selected().join('、')].length>120&&e.target.checked){
   e.target.checked=false;status.textContent='登録できる種目名は合計120文字までです。選択済みの種目を減らしてください。';status.hidden=false;
  }else{status.hidden=true;if(onFilter)onFilter();}
  syncExtraUx364();
 });
 syncExtraUx364();
 if(onFilter)box.append(scheduleButton037('種目をすべて解除',()=>{for(const i of inputs)i.checked=false;syncExtraUx364();onFilter();}));
 return {box,selected,syncExtraUx364,get value(){return inputs.every(i=>i.checked===i.defaultChecked)?initial:selected().join('、');}};""")
replace("legacyRosterLoadedReset186();eventKind85.select.value='';syncEventKind47();eventPicker112.paint();","legacyRosterLoadedReset186();eventRaces47.syncExtraUx364();eventKind85.select.value='';syncEventKind47();eventPicker112.paint();")
p.write_bytes(s.encode())
print(hashlib.sha256(p.read_bytes()).hexdigest())
