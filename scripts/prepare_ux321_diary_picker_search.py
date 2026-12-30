"""Coach diary roster name search, exact UX320; no new query."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='34e654976f37ee9d52d62ed997c0d250676b9363a198a18f4b46da4810212655':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace('<label>選手<select id="diaryAthlete39" aria-label="日誌を確認する選手" disabled></select></label>',
 '''<div id="diarySearchWrapUx321" hidden><label>選手名で検索<input id="diarySearchUx321" type="search" placeholder="氏名の一部を入力" autocomplete="off" disabled></label><button type="button" class="soft" id="diarySearchClearUx321" disabled>検索をクリア</button><p id="diarySearchCountUx321" role="status" class="muted"></p></div><label>選手<select id="diaryAthlete39" aria-label="日誌を確認する選手" disabled></select></label>''')
replace('#diary39 #diaryAthlete39,#diary39 #diaryRosterRetry132{min-height:44px;width:100%}',
 '''#diary39 #diaryAthlete39,#diary39 #diaryRosterRetry132{min-height:44px;width:100%}
#diary39 #diarySearchWrapUx321[hidden]{display:none!important}
#diary39 #diarySearchUx321,#diary39 #diarySearchClearUx321{box-sizing:border-box;min-width:0;max-width:100%;width:100%;min-height:44px}
#diary39 #diarySearchCountUx321{overflow-wrap:anywhere;margin:5px 0}
''')
replace('const sync=()=>{refresh.disabled=more.disabled=busy||editing();monthFilter.lock(busy||editing());if(recordMode&&attached())$(\'diaryAthlete39\').disabled=editing();};',
 '''const sync=()=>{refresh.disabled=more.disabled=busy||editing();monthFilter.lock(busy||editing());if(recordMode&&attached()){$('diaryAthlete39').disabled=editing();setDiarySearchLockUx321(editing());}};''')
replace('let diaryGeneration39=0,diaryRoster132=[];','''let diaryGeneration39=0,diaryRoster132=[],diaryPickerRowsUx321=[];
function clearDiarySearchUx321(){
 diaryPickerRowsUx321=[];$('diarySearchWrapUx321').hidden=true;
 $('diarySearchUx321').value='';$('diarySearchUx321').disabled=true;$('diarySearchClearUx321').disabled=true;
 $('diarySearchCountUx321').textContent='';
}
function setDiarySearchLockUx321(locked){
 const search=$('diarySearchUx321');
 search.disabled=!!locked||$('diarySearchWrapUx321').hidden||!diaryPickerRowsUx321.length;
 $('diarySearchClearUx321').disabled=search.disabled||!search.value;
}
function renderDiaryPickerUx321(){
 const picker=$('diaryAthlete39'),search=$('diarySearchUx321');
 const selected=diaryPickerRowsUx321.find(a=>a.id===picker.value),key=competitionNameKey56(search.value);
 const rows=diaryPickerRowsUx321.filter(a=>!key||a.key.includes(key));
 const matches=selected&&rows.some(a=>a.id===selected.id),options=document.createDocumentFragment();
 options.append(new Option('選手を選択',''));
 if(selected&&!matches)options.append(new Option(selected.label+'（選択中・検索対象外）',selected.id));
 for(const a of rows)options.append(new Option(a.label,a.id));
 picker.replaceChildren(options);picker.value=selected?selected.id:'';
 $('diarySearchCountUx321').textContent=rows.length.toLocaleString('ja-JP')+'名が一致（全'+diaryPickerRowsUx321.length.toLocaleString('ja-JP')+'名）'+
  (!rows.length?'。氏名を変えて検索してください。':'')+(selected&&!matches?' 選択中の選手は維持しています。':'');
 setDiarySearchLockUx321(picker.disabled);
}
$('diarySearchUx321').oninput=()=>{if(canReviewDiary132()&&!$('diarySearchUx321').disabled)renderDiaryPickerUx321();};
$('diarySearchClearUx321').onclick=()=>{if(!canReviewDiary132()||$('diarySearchUx321').disabled)return;$('diarySearchUx321').value='';renderDiaryPickerUx321();$('diarySearchUx321').focus();};
''')
replace("const picker=$('diaryAthlete39');picker.replaceChildren();picker.disabled=true;\n $('diaryStatus39')","const picker=$('diaryAthlete39');picker.replaceChildren();picker.disabled=true;clearDiarySearchUx321();\n $('diaryStatus39')")
replace("diaryRoster132=[];picker.replaceChildren();picker.disabled=true;$('diaryRosterRetry132').hidden=true;","diaryRoster132=[];picker.replaceChildren();picker.disabled=true;clearDiarySearchUx321();$('diaryRosterRetry132').hidden=true;")
replace("""  picker.add(new Option('選手を選択',''));
  const counts=new Map(),seen=new Map();
  for(const a of rows){const name=competitionNameKey56(a.name);counts.set(name,(counts.get(name)||0)+1);}
  for(const a of rows){const name=competitionNameKey56(a.name),n=(seen.get(name)||0)+1;seen.set(name,n);
   // Names only for normal rows; same-name entries get an ordinal instead
   // of exposing unrelated grade/event text in the native select.
   picker.add(new Option(a.name+(counts.get(name)>1?'（同姓同名 '+n+'/'+counts.get(name)+'）':''),a.id));
  }
  picker.disabled=!rows.length;""","""  const counts=new Map(),seen=new Map();
  for(const a of rows){const name=competitionNameKey56(a.name);counts.set(name,(counts.get(name)||0)+1);}
  diaryPickerRowsUx321=rows.map(a=>{const name=competitionNameKey56(a.name),n=(seen.get(name)||0)+1;seen.set(name,n);
   // Keep existing name-only labels and stable same-name ordinals across filters.
   return {id:a.id,key:name,label:a.name+(counts.get(name)>1?'（同姓同名 '+n+'/'+counts.get(name)+'）':'')};
  });
  picker.disabled=!rows.length;$('diarySearchWrapUx321').hidden=rows.length<=10;renderDiaryPickerUx321();""")
replace("const a=diaryRoster132.find(a=>a.id===picker.value);\n root.individualHistoryV1?.trend?.dispose();","const a=diaryRoster132.find(a=>a.id===picker.value);\n if(!$('diarySearchWrapUx321').hidden)renderDiaryPickerUx321();\n root.individualHistoryV1?.trend?.dispose();")
replace("$('diaryAthlete39').replaceChildren();$('diaryAthlete39').disabled=true;$('diaryStatus39').textContent='';","$('diaryAthlete39').replaceChildren();$('diaryAthlete39').disabled=true;clearDiarySearchUx321();$('diaryStatus39').textContent='';")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
