"""Find a name in already-authorized ranking results, without recalculating ranks."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='7ffcc3c6bd92ff8d401e19f664f0a589184d077a576e713f2a98f4742218b3dd':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("""function rankingListV1(out,rows,render,empty='該当する記録はありません。'){
 out.replaceChildren();if(!rows.length){out.textContent=empty;return;}
 const count=document.createElement('p'),list=document.createElement('div');count.className='rank-v1-caption';count.textContent=rows.length+'人のランキング（同順位あり）';list.className='rank-v1-list';out.append(count,list);
 let shown=0;const more=document.createElement('button');more.type='button';more.textContent='続きを表示';const draw=()=>{for(const row of rows.slice(shown,shown+50))list.append(render(row));shown=Math.min(shown+50,rows.length);more.hidden=shown>=rows.length;};more.onclick=draw;out.append(more);draw();
}""","""function rankingListV1(out,rows,render,empty='該当する記録はありません。',nameOf=r=>r.display_name??r.name??''){
 out.replaceChildren();if(!rows.length){out.textContent=empty;return;}
 const count=document.createElement('p'),list=document.createElement('div');count.className='rank-v1-caption';count.textContent=rows.length+'人のランキング（同順位あり）';list.className='rank-v1-list';out.append(count);
 let shown=0,visible=rows,search=null,clear=null,status=null;
 const active=()=>out.isConnected&&list.parentElement===out;
 // Only search data already returned, validated and ranked within the active
 // server-authorized scope. Never turn a name match into a new ranking.
 if(rows.length>50){
  search=document.createElement('input');search.type='search';search.autocomplete='off';
  search.placeholder='氏名の一部を入力';search.setAttribute('aria-label','ランキング結果の選手名');
  search.style.minWidth='0';search.style.maxWidth='100%';search.style.minHeight='44px';
  const label=rankingFilterV1(search,'ランキング結果の選手名で検索');
  clear=document.createElement('button');clear.type='button';clear.className='soft';clear.textContent='検索をクリア';clear.disabled=true;clear.style.minHeight='44px';
  status=document.createElement('p');status.className='rank-v1-caption';status.setAttribute('role','status');
  out.append(label,clear,status);
 }
 out.append(list);
 const more=document.createElement('button');more.type='button';more.textContent='続きを表示';
 const draw=()=>{if(!active())return;for(const row of visible.slice(shown,shown+50))list.append(render(row));shown=Math.min(shown+50,visible.length);more.hidden=shown>=visible.length;};
 const filter=()=>{
  if(!active()||!search)return;
  const key=competitionNameKey56(search.value);
  visible=key?rows.filter(row=>competitionNameKey56(nameOf(row)).includes(key)):rows;
  clear.disabled=!search.value;status.textContent=key?visible.length+'人一致（元の順位のまま）':'';
  list.replaceChildren();shown=0;draw();
 };
 if(search){search.addEventListener('input',filter);clear.onclick=()=>{if(!active())return;search.value='';filter();search.focus();};}
 more.onclick=draw;out.append(more);draw();
}""")
replace("location?'この拠点・期間の記録がありません。':'記録がありません。');","location?'この拠点・期間の記録がありません。':'記録がありません。',r=>selectedRows.get(r.athlete_id)?.name??'');")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
