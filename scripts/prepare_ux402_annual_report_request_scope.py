"""Annual report year changes supersede old reads and print content."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='15825bd345e3fc031bacf373dc0df11ac4524b8c74009d6d0318c8082a7820b3':
    raise ValueError('Unexpected UX401 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected annual report anchor')
    s=s.replace(old,new,1)
replace(""" const report=document.createElement('div');
 const makeButton=scheduleButton037('年度報告書を集計',load);
 const printing=scheduleButton037('報告書を印刷・PDF保存',()=>{
  if(!current()||!report.childElementCount)return;""",
""" const report=document.createElement('div');
 let reportReadUx402=0,reportYearUx402=null,reportKindUx402=null;
 const makeButton=scheduleButton037('年度報告書を集計',load);
 const printing=scheduleButton037('報告書を印刷・PDF保存',()=>{
  if(!current()||printing.disabled||!report.childElementCount||!input.checkValidity()||reportYearUx402!==Number(input.value)||reportKindUx402!==panel.dataset.teamKind)return;""")
replace(""" input.oninput=()=>{report.replaceChildren();printing.disabled=true;};
 const labels={practice:'練習',competition:'大会',camp:'合宿',closure:'休業',meeting:'会議',makeup:'振替',other:'その他'};""",
""" input.oninput=()=>{
  if(!current())return;
  reportReadUx402++;reportYearUx402=reportKindUx402=null;
  report.replaceChildren();printing.disabled=true;makeButton.disabled=false;
  status.textContent=input.checkValidity()?'年度を変更しました。年度報告書を集計してください。':'2000〜2200年の報告年度を入力してください。';
 };
 const labels={practice:'練習',competition:'大会',camp:'合宿',closure:'休業',meeting:'会議',makeup:'振替',other:'その他'};""")
replace(""" async function load(){
  if(!current()||!input.reportValidity())return;
  const fiscal=Number(input.value),params=JSON.stringify({t:team,fiscal_year:fiscal});
  status.textContent='集計中…';makeButton.disabled=true;printing.disabled=true;report.replaceChildren();
  try{
   const activity=await request('/rest/v1/rpc/team_annual_report_046',{method:'POST',body:params});
   let finance=null,school=null,competitive=null;
   if(['elementary_school','middle_school','high_school'].includes(panel.dataset.teamKind)){
    school=await request('/rest/v1/rpc/school_activity_report_047',{method:'POST',body:params});
   }
   if(['university','company'].includes(panel.dataset.teamKind)){
    competitive=await request('/rest/v1/rpc/competitive_team_report_048',{method:'POST',body:params});
   }
   if(panel.dataset.teamKind==='club'){
    const settings=await scheduleRows037('organization_modules_041',{team_id:'eq.'+team});
    if(settings[0]?.club_finance===true)finance=await request('/rest/v1/rpc/club_finance_rows_041',{method:'POST',body:params});
   }
   if(!current()||Number(input.value)!==fiscal)return;""",
""" async function load(){
  if(!current()||makeButton.disabled||!input.reportValidity())return;
  const fiscal=Number(input.value),params=JSON.stringify({t:team,fiscal_year:fiscal}),kind=panel.dataset.teamKind;
  const generation=++reportReadUx402,latest=()=>current()&&reportReadUx402===generation;
  const valid=()=>latest()&&input.checkValidity()&&Number(input.value)===fiscal&&panel.dataset.teamKind===kind;
  reportYearUx402=reportKindUx402=null;
  status.textContent='集計中…';makeButton.disabled=true;printing.disabled=true;report.replaceChildren();
  try{
   const activity=await request('/rest/v1/rpc/team_annual_report_046',{method:'POST',body:params});
   if(!valid())return;
   let finance=null,school=null,competitive=null;
   if(['elementary_school','middle_school','high_school'].includes(kind)){
    school=await request('/rest/v1/rpc/school_activity_report_047',{method:'POST',body:params});
   }
   if(['university','company'].includes(kind)){
    competitive=await request('/rest/v1/rpc/competitive_team_report_048',{method:'POST',body:params});
   }
   if(kind==='club'){
    const settings=await scheduleRows037('organization_modules_041',{team_id:'eq.'+team},valid);
    if(!valid())return;
    if(settings[0]?.club_finance===true)finance=await request('/rest/v1/rpc/club_finance_rows_041',{method:'POST',body:params});
   }
   if(!valid())return;""")
replace("""   printing.disabled=false;status.textContent='';
  }catch{if(current())status.textContent='年度報告書を取得できませんでした。';}
  finally{if(current())makeButton.disabled=false;}
 }
};""",
"""   reportYearUx402=fiscal;reportKindUx402=kind;printing.disabled=false;status.textContent='';
  }catch{if(valid())status.textContent='年度報告書を取得できませんでした。';}
  finally{if(latest()){
   makeButton.disabled=false;
   if(!valid()){report.replaceChildren();printing.disabled=true;status.textContent='条件が変更されました。年度報告書を集計してください。';}
  }}
 }
};""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
