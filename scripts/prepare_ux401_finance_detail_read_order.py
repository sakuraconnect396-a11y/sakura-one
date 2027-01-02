"""Keep confirmed cash and fixed-expense lists from stale reads."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='0d14d1796994e0bdac80bceda91343466f4fafbae4c3cae2841edcbe6e71e905':
    raise ValueError('Unexpected UX400 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected finance detail read anchor')
    s=s.replace(old,new,1)
replace("""  async function loadLedger(){
   try{
    const entries=await request('/rest/v1/club_cash_entries_041?'+new URLSearchParams({team_id:'eq.'+team,select:'id,title,kind,amount,occurred_on,voided,location_id,course',order:'occurred_on.desc,id.desc',limit:'50'}));
    if(!current()||!cash.open)return;""",
"""  let ledgerReadUx401=0,rulesReadUx401=0;
  async function loadLedger(){
   if(!current()||!cash.open)return;
   const generation=++ledgerReadUx401,latest=()=>current()&&cash.open&&ledgerReadUx401===generation;
   try{
    const entries=await request('/rest/v1/club_cash_entries_041?'+new URLSearchParams({team_id:'eq.'+team,select:'id,title,kind,amount,occurred_on,voided,location_id,course',order:'occurred_on.desc,id.desc',limit:'50'}));
    if(!latest())return;""")
replace("""   }catch(e){if(current())ledger.textContent='入出金一覧を取得できませんでした。';}
  }
  async function loadRules(){
   try{
    const result=await scheduleRows037('club_expense_rules_041',{team_id:'eq.'+team,order:'from_month,id'});
    if(!current()||!fixed.open)return;""",
"""   }catch(e){if(latest())ledger.textContent='入出金一覧を取得できませんでした。';}
  }
  async function loadRules(){
   if(!current()||!fixed.open)return;
   const generation=++rulesReadUx401,latest=()=>current()&&fixed.open&&rulesReadUx401===generation;
   try{
    const result=await scheduleRows037('club_expense_rules_041',{team_id:'eq.'+team,order:'from_month,id'},latest);
    if(!latest())return;""")
replace("""   }catch(e){if(current())rules.textContent='固定経費を取得できませんでした。';}
  }
  cash.ontoggle=()=>{if(cash.open)loadLedger();};fixed.ontoggle=()=>{if(fixed.open)loadRules();};""",
"""   }catch(e){if(latest())rules.textContent='固定経費を取得できませんでした。';}
  }
  cash.ontoggle=()=>{if(cash.open)loadLedger();else ledgerReadUx401++;};fixed.ontoggle=()=>{if(fixed.open)loadRules();else rulesReadUx401++;};""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
