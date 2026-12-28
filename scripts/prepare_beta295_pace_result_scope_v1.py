"""Exact beta294: tie pace calculation actions to the visible current inputs."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='ce88ecf872d599ed1c144e9a865ef3f5e72f84758bf44287f27c9b5e9ac4e4cb'
x=p.read_text();start=x.index('function appendPace038(');end=x.index('function developmentStandard038(',start);part=x[start:end]
def rep(a,b):
 global part
 assert part.count(a)==1,(a[:100],part.count(a))
 part=part.replace(a,b)
rep(""" form.elements.segment.value='400';root.append(out,saved);
 function show(raw,status){
  const parts=""",""" form.elements.segment.value='400';root.append(out,saved);
 const resultStatus295=form.querySelector('[role=status]');
 const changed295=()=>{
  if(out.querySelector('table'))out.replaceChildren(scheduleElement037('p','入力を変更しました。もう一度計算してください。'));
 };
 form.addEventListener('input',changed295);form.addEventListener('change',changed295);
 function show(raw,status,stored295=false){
  if(!current())return;
  out.replaceChildren();status.textContent='';
  const parts=""")
rep("""  if(!raw.name.trim()||seconds<.001||seconds>10000000||distance<1||segment<1||splitCount>1000){status.textContent='距離・時間を確認してください。区間は1,000件までです。';return;}
  const data={name:raw.name.trim(),distance,seconds,segment};""","""  const name=String(raw.name??'').trim();
  if(!name||name.length>100||![seconds,distance,segment,splitCount].every(Number.isFinite)||seconds<.001||seconds>10000000||distance<1||distance>1000000||segment<1||segment>1000000||splitCount>1000){status.textContent='距離・時間を確認してください。区間は1,000件までです。';return;}
  const data={name,distance,seconds,segment};""")
rep("""  const share=scheduleButton037('共有・コピー',async()=>{
   try{const text=""","""  const share=scheduleButton037('共有・コピー',async()=>{
   if(!current()||!out.contains(share))return;
   try{const text=""")
rep("""  const save=scheduleButton037('通過タイムを保存',async()=>{
   if(!current()||save.disabled)return;save.disabled=true;
   try{await developmentWrite038('saved_paces',data);feedback.textContent='保存しました。';loadSaved();}
   catch(e){feedback.textContent=e.code==='23505'?'保存済みです。':'保存できませんでした。';}
   finally{save.disabled=false;}
  });
  out.replaceChildren(scheduleElement037('h4','通過タイム表'),share,save,feedback,table);""","""  let saved295=stored295;
  const save=scheduleButton037(stored295?'保存済み':'通過タイムを保存',async()=>{
   if(!current()||!out.contains(save)||save.disabled||saved295)return;save.disabled=true;
   try{await developmentWrite038('saved_paces',data);saved295=true;feedback.textContent='保存しました。';if(current())loadSaved();}
   catch(e){saved295=e.code==='23505';feedback.textContent=saved295?'保存済みです。':'保存できませんでした。';}
   finally{save.disabled=saved295;if(saved295)save.textContent='保存済み';}
  });save.disabled=stored295;
  const caption=scheduleElement037('p',[data.name,distance.toLocaleString('ja-JP')+'m',paceTime038(seconds),'区間'+segment.toLocaleString('ja-JP')+'m'].join(' ／ '));
  out.replaceChildren(scheduleElement037('h4','通過タイム表'),caption,share,save,feedback,table);""")
rep("""   for(const row of rows)saved.append(scheduleButton037(row.name,()=>show({...row,seconds:Number(row.seconds).toFixed(3)},saved)));""","""   for(const row of rows)saved.append(scheduleButton037(row.name,()=>{
    if(!current())return;
    const raw={...row,seconds:Number(row.seconds).toFixed(3)};
    examples.select.value='';
    for(const key of ['name','distance','seconds','segment'])form.elements[key].value=String(raw[key]??'');
    show(raw,resultStatus295,true);
   }));""")
x=x[:start]+part+x[end:];assert x.count('更新294')==1;p.write_text(x.replace('更新294','更新295'))
