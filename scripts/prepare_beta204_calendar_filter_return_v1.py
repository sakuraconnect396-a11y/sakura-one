"""β203 -> β204: retain explicit schedule filtering for the same child/team."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='8c657a2e2eeae50d74321200f0c7ebe660f30539f7859070465f710a286c6e83'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新203）','（更新204）')
rep(""" const filter=scheduleSelect037('予定の絞り込み',[['all','全拠点'],['affiliation','所属拠点'],['personal','個人予定'],['team','チーム予定']]);
 const setSites=items=>{""",""" const filter=scheduleSelect037('予定の絞り込み',[['all','全拠点'],['affiliation','所属拠点'],['personal','個人予定'],['team','チーム予定']]);
 // Keep an explicit filter only in this mounted team/child view. Never
 // persist it across logout or silently carry it to another child.
 let chosenFilter204=null;
 const filterNote204=scheduleElement037('small');filterNote204.dataset.filterNote204='';filterNote204.setAttribute('role','status');filterNote204.hidden=true;
 filter.wrap.append(filterNote204);
 const setSites=items=>{""")
rep("""  filter.select.value=linked.length===1?'site:'+linked[0].id:'affiliation';
 }
 defaultSite();""","""  if(!coach&&chosenFilter204!==null){
   if([...filter.select.options].some(o=>o.value===chosenFilter204)){
    filter.select.value=chosenFilter204;return;
   }
   chosenFilter204=null;filterNote204.hidden=false;
   filterNote204.textContent='選択していた拠点が表示対象外になったため、所属拠点に戻しました。';
  }
  filter.select.value=linked.length===1?'site:'+linked[0].id:'affiliation';
 }
 defaultSite();""")
rep(""" person.select.onchange=()=>{
  raceFallback=null;
  const child=siblingPicker();""",""" person.select.onchange=()=>{
  raceFallback=null;
  chosenFilter204=null;filterNote204.hidden=true;
  const child=siblingPicker();""")
rep(""" };filter.select.onchange=()=>{raceFallback=null;siteRequest98++;draw();};""",""" };filter.select.onchange=()=>{
  raceFallback=null;filterNote204.hidden=true;
  if(!coach)chosenFilter204=filter.select.value;
  else siteRequest98++;
  draw();
 };""")
p.write_text(s)
