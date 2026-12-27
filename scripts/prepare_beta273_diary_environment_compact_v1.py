"""Exact Beta272: keep weather/venue visible; fold optional environment detail."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='637d5e38edeb18cb2a5ede465172688bb7e8da80187eb0b8210af79c57663787'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep(" const grid=document.createElement('div');grid.className='diary-env-grid036';root.append(grid);\n const controls=new Map();", """ const advanced=scheduleElement037('details'),advancedSummary=scheduleElement037('summary');
 advanced.className='diary-environment-detail273';
 const grid=document.createElement('div');grid.className='diary-env-grid036';advanced.append(advancedSummary,grid);
 const controls=new Map();
 function summarize273(){
  const count=[...controls.values()].filter(input=>input.value!==''||input.validity.badInput).length;
  advancedSummary.textContent='走路・気温・風など'+(count?'（'+count+'項目入力済み）':'（任意）');
  return count;
 }
 grid.addEventListener('input',summarize273);grid.addEventListener('change',summarize273);
 // Native constraint validation must reveal invalid optional input before focus.
 grid.addEventListener('invalid',()=>{advanced.open=true;},true);""")
rep(" root.append(venue.root);\n return {root,values(){"," root.append(venue.root,advanced);advanced.open=summarize273()>0;\n return {root,values(){")
rep(" },clear(){selected='';refresh();for(const input of controls.values())input.value='';venue.clear();}};", " },clear(){selected='';refresh();for(const input of controls.values())input.value='';venue.clear();summarize273();advanced.open=false;}};")
rep('</style><style id="diarySharing272">','''</style><style id="diaryEnvironment273">
#cloud20 .diary-environment-detail273{margin:.6rem 0 0;padding:0 .45rem;border:1px solid #e7cbd9;border-radius:10px;background:#fcecf3}
#cloud20 .diary-environment-detail273>summary{min-height:44px;padding:.4rem 0;align-content:center;cursor:pointer;color:#851b4b;font-size:.9rem;overflow-wrap:anywhere}
#cloud20 .diary-environment-detail273[open]{padding-bottom:.5rem}
</style><style id="diarySharing272">''')
rep('更新272','更新273')
p.write_text(x)
