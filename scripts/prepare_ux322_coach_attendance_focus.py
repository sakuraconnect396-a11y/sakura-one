"""Retain the verified coach attendance date/site across local redraw and refresh."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='b4bc552f34267c2ec56b87a002332f8e5e8ce61673914d25af54850fdfed6c00':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
start=x.index('async function renderCoachAttendance136(')
end=x.index('\nlet homeMonth51=',start)
part=x[start:end]
def replace(a,b):
 global part
 if part.count(a)!=1:raise ValueError(('Unexpected anchor count',part.count(a),a[:80]))
 part=part.replace(a,b)
replace(' let localVersion=0;',' let localVersion=0,focusSiteUx322="",focusDateUx322="";')
replace(" watchLocations58(scope,team,items=>syncOptions58(scope,items,true));",
""" // Restore only a site confirmed by the latest authorized response.
 if([...scope.options].some(o=>o.value===focusSiteUx322&&!o.disabled))scope.value=focusSiteUx322;
 else{focusSiteUx322='';focusDateUx322='';}
 watchLocations58(scope,team,items=>syncOptions58(scope,items,true));""")
replace(' function chooseDate(){\n  picker.replaceChildren();',
''' function chooseDate(){
  if(!current())return;
  picker.replaceChildren();''')
replace('  if(nextDate)picker.value=nextDate;\n  drawAttendance();',
'''  if([...picker.options].some(o=>o.value===focusDateUx322))picker.value=focusDateUx322;
  else if(nextDate)picker.value=nextDate;
  drawAttendance();''')
replace(' function drawAttendance(){\n results.replaceChildren();',
''' function drawAttendance(){
 if(!current())return;
 focusSiteUx322=scope.value;focusDateUx322=picker.value;
 results.replaceChildren();''')
replace(" }catch{if(current()){const retry=scheduleButton037('出欠を再取得',loadAttendance);",
""" }catch(error){if(current()){if(error?.isAccessError||error?.isKnownAuthError){focusSiteUx322='';focusDateUx322='';}const retry=scheduleButton037('出欠を再取得',loadAttendance);""")
p.write_text(x[:start]+part+x[end:])
print(hashlib.sha256(p.read_bytes()).hexdigest())
