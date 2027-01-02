"""Large development roster local search; exact UX327 input, no new API."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='fe65bbd29c55d5df8fd3a48e6750c83e4e5a6387ca0c1ff16c041ded653c84f1':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace('#development038 input[type=date]{box-sizing:border-box;width:100%;min-width:0;max-width:100%}', '''#development038 input[type=date]{box-sizing:border-box;width:100%;min-width:0;max-width:100%}
#development038 [data-development-search-ux328] input,#development038 [data-development-search-ux328] button{box-sizing:border-box;width:100%;min-width:0;max-width:100%;min-height:44px}
#development038 [data-development-search-ux328] p{margin:5px 0;overflow-wrap:anywhere}''')
replace("const athletes=await scheduleRows037('athletes',{team_id:'eq.'+t,select:'id,name,status,user_id,grade,competition_category',order:'name,id'});",
"""const athletes=await scheduleRows037('athletes',{team_id:'eq.'+t,select:'id,name,status,user_id,grade,competition_category',order:'name,id'},()=>current()&&content.isConnected&&team.select.value===t);""")
replace("    selection.append(content);personal.replaceChildren(athlete.wrap,best);",
"""    selection.append(content);personal.replaceChildren(athlete.wrap,best);
    // Only a large coach roster benefits from search; parents/athletes
    // retain their existing linked-child/self selection. No query on typing.
    let renderSearchUx328=null;
    if(coach&&shown.length>10){
     const searchBox=document.createElement('div'),label=scheduleElement037('label','選手名で検索'),input=document.createElement('input'),count=scheduleElement037('p');
     searchBox.setAttribute('data-development-search-ux328','');input.type='search';input.placeholder='氏名の一部を入力';input.autocomplete='off';input.setAttribute('aria-label','育成記録の選手名で検索');count.setAttribute('role','status');
     const valid=()=>current()&&content.isConnected&&athlete.select.isConnected&&team.select.value===t&&searchBox.isConnected;
     const clear=scheduleButton037('検索をクリア',()=>{if(!valid())return;input.value='';renderSearchUx328();input.focus();});
     label.append(input);searchBox.append(label,clear,count);personal.prepend(searchBox);
     // Preserve stable IDs and distinguish same names without adding personal data.
     const totals=new Map(),seen=new Map();
     for(const a of shown){const k=competitionNameKey56(a.name);totals.set(k,(totals.get(k)||0)+1);}
     const roster=shown.map(a=>{const key=competitionNameKey56(a.name),n=(seen.get(key)||0)+1;seen.set(key,n);return {id:a.id,key,label:a.name+(totals.get(key)>1?'（同姓同名 '+n+'/'+totals.get(key)+'）':'')};});
     renderSearchUx328=()=>{
      if(!valid())return;
      const selected=roster.find(a=>a.id===athlete.select.value),key=competitionNameKey56(input.value);
      const matches=roster.filter(a=>!key||a.key.includes(key)),outside=selected&&!matches.some(a=>a.id===selected.id);
      const options=document.createDocumentFragment();
      if(outside)options.append(new Option(selected.label+'（選択中・検索対象外）',selected.id));
      for(const a of matches)options.append(new Option(a.label,a.id));
      athlete.select.replaceChildren(options);athlete.select.value=selected?.id||'';
      count.textContent=matches.length.toLocaleString('ja-JP')+'名が一致（全'+roster.length.toLocaleString('ja-JP')+'名）'+(outside?' 選択中の選手は維持しています。':'')+(!matches.length?' 氏名を変えて検索してください。':'');
      clear.disabled=!input.value;
     };
     input.oninput=renderSearchUx328;renderSearchUx328();
    }""")
replace("    athlete.select.onchange=load;", """    athlete.select.onchange=()=>{if(!current()||!content.isConnected||!athlete.select.isConnected||team.select.value!==t)return;renderSearchUx328?.();load();};""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
