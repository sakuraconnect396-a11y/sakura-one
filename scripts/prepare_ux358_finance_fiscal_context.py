"""Pin finance display and CSV to the successfully read fiscal year."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='0401587396686e9a97f0a48bfc2b4b2cb5b21d3ddc8fff45f4ed3ab1273d68c7':
 raise ValueError('Unexpected UX357 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one(""" const exportButton=scheduleButton037('年間CSVを出力',()=>downloadFinance041(filtered(),Number(yearInput.value)));exportButton.disabled=true;""",""" const fiscalStatusUx358=scheduleElement037('p');fiscalStatusUx358.setAttribute('role','status');
 let loadedYearUx358=null,pendingEditUx358=false;
 const matchesYearUx358=()=>current()&&yearInput.checkValidity()&&loadedYearUx358===Number(yearInput.value);
 const exportButton=scheduleButton037('年間CSVを出力',()=>{if(!exportButton.disabled&&matchesYearUx358())downloadFinance041(filtered(),loadedYearUx358);});exportButton.disabled=true;""")
one(""" body.append(controls,scheduleButton037('再集計',load),exportButton,register,feedback,list,transactions);""",""" body.append(controls,scheduleButton037('再集計',load),exportButton,register,feedback,fiscalStatusUx358,list,transactions);""")
one(""" function draw(){
  const visible=filtered(),total=financeTotal041(visible);""",""" function draw(){
  if(!matchesYearUx358())return;
  const visible=filtered(),total=financeTotal041(visible);""")
one("""   const month=plannerIso26(new Date(Number(yearInput.value),i,1));""","""   const month=plannerIso26(new Date(loadedYearUx358,i,1));""")
one("""  list.replaceChildren(stats,scheduleElement037('p','月謝の請求は請求月、現金収支は入金日で集計します。月謝に拠点の情報がない場合は「拠点未割当」に含めます。'),months);""","""  const fiscalTitle=scheduleElement037('h4',loadedYearUx358+'年度（'+loadedYearUx358+'年4月〜'+(loadedYearUx358+1)+'年3月）');
  list.replaceChildren(fiscalTitle,stats,scheduleElement037('p','月謝の請求は請求月、現金収支は入金日で集計します。月謝に拠点の情報がない場合は「拠点未割当」に含めます。'),months);""")
one(""" async function load(){
  const g=++generation;exportButton.disabled=true;
  if(!yearInput.reportValidity())return;
  const yearValue=Number(yearInput.value);
  list.textContent='集計中…';rows=[];
  try{
   const result=await request('/rest/v1/rpc/club_finance_rows_041',{method:'POST',body:JSON.stringify({t:team,fiscal_year:yearValue})});
   if(!current()||g!==generation)return;
   rows=result;filters(site.select,[...registeredSites,...rows.map(r=>r.site)]);filters(course.select,rows.map(r=>r.course));draw();exportButton.disabled=false;
  }catch(e){if(current()&&g===generation)list.textContent='収支データを取得できませんでした。';}
 }
 site.select.onchange=course.select.onchange=()=>{if(!exportButton.disabled)draw();};yearInput.onchange=load;load();""",""" function clearFiscalUx358(message){
  generation++;loadedYearUx358=null;exportButton.disabled=true;rows=[];
  list.replaceChildren();fiscalStatusUx358.textContent=message;
 }
 function invalidYearUx358(){return '2000〜2200年の会計年度を入力してください。';}
 async function load(){
  if(!current())return;
  pendingEditUx358=false;
  clearFiscalUx358(yearInput.checkValidity()?'集計中…':invalidYearUx358());
  if(!yearInput.reportValidity())return;
  const g=generation,yearValue=Number(yearInput.value);
  const stillRequested=()=>current()&&g===generation&&yearInput.checkValidity()&&Number(yearInput.value)===yearValue;
  try{
   const result=await request('/rest/v1/rpc/club_finance_rows_041',{method:'POST',body:JSON.stringify({t:team,fiscal_year:yearValue})});
   if(!stillRequested())return;
   rows=result;loadedYearUx358=yearValue;filters(site.select,[...registeredSites,...rows.map(r=>r.site)]);filters(course.select,rows.map(r=>r.course));fiscalStatusUx358.textContent='';draw();exportButton.disabled=false;
  }catch(e){if(stillRequested())clearFiscalUx358('収支データを取得できませんでした。');}
 }
 site.select.onchange=course.select.onchange=()=>{if(!exportButton.disabled)draw();};
 yearInput.oninput=()=>{if(current()){pendingEditUx358=true;clearFiscalUx358(yearInput.checkValidity()?'年度を変更しました。入力を確定すると再集計します。':invalidYearUx358());}};
 // Returning to the original value can leave the input's native change
 // event silent. Commit the pending edit on blur without a second fetch.
 yearInput.onchange=load;
 yearInput.onblur=()=>{if(pendingEditUx358&&current()&&yearInput.checkValidity())load();};
 load();""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
