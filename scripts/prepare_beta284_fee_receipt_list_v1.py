"""Exact beta283: reject inconsistent complete receipt lists before calculating totals."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);p=root/'index.html';old=root/'coach-fee-receipts-175.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='79def4a39a95f15ba4f7e4bc2bc76f9bd7165e347dc921f13a638235074eeff1'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='d3d90ddc134204a53740d465927857781e676b6148c83c4e41f466889cf35807'
x=old.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("const receiptKeys=", """// A paginated list might overlap or contain inconsistent month rows. Never
// show a partial/doubled balance or enable receipt operations on such a list.
const listMismatch284='月謝の一覧に重複または不一致があります。月謝を読み直してください。';
function completeList284(data,month){
 return Array.isArray(data)&&data.every(b=>b&&typeof b.id==='string'&&b.id&&
  typeof b.athlete_id==='string'&&b.athlete_id&&b.billing_month===month+'-01'&&typeof b.name==='string')&&
  new Set(data.map(b=>b.id)).size===data.length&&new Set(data.map(b=>b.athlete_id)).size===data.length;
}
const receiptKeys=""")
rep("if(!Array.isArray(data)||data.some(b=>!b||typeof b.id!=='string'||b.billing_month!==month+'-01'||typeof b.name!=='string')||new Set(data.map(b=>b.id)).size!==data.length)throw Error('Invalid receipt list');","if(!completeList284(data,month)){progress.textContent=listMismatch284;return;}")
rep("   fetched=month;bills=data;pairs=availablePairs;status.textContent='';","   if(!completeList284(data,month)){status.textContent=listMismatch284;return;}\n   fetched=month;bills=data;pairs=availablePairs;status.textContent='';")
(root/'coach-fee-receipts-284.mjs').write_text(x)
x=p.read_text()
rep('./coach-fee-receipts-175.mjs','./coach-fee-receipts-284.mjs')
rep('更新283','更新284');p.write_text(x)
