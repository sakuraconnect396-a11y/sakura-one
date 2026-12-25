"""Beta174 -> refresh authoritative receipt list after confirmed or explicitly checked changes."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'coach-fee-receipts-v1.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d163d1e6b22e7b612901244700ce686a5450a2472893d0ce6c30ad2bf2430ba2'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='a27626e51398991ed5de120bf2afd1911afb90fd2b37d65d62b12a021fe4fbf2'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
replace("function clear(){bills=[];pairs=null;fetched=null;selected=null;visible=40;decision.replaceChildren();draw();}","""function clear(){bills=[];pairs=null;fetched=null;selected=null;visible=40;decision.replaceChildren();draw();}
 // API acknowledgement contains no exact receipt timestamp. Always read the
 // authoritative list before enabling another action; never invent a row or write a second time.
 async function reloadAfterReceipt175(month,limit,expected){
  if(!active()||pending||select.value!==month)return;
  const progress=el('p','最新の一覧を読み込んでいます…');status.append(progress);
  try{
   const [data,availablePairs]=await Promise.all([api.list(month),typeof api.pairs==='function'?api.pairs().catch(()=>null):null]);
   if(!active()||select.value!==month)return;
   if(!Array.isArray(data)||data.some(b=>!b||typeof b.id!=='string'||b.billing_month!==month+'-01'||typeof b.name!=='string')||new Set(data.map(b=>b.id)).size!==data.length)throw Error('Invalid receipt list');
   if(expected.some(({bill,state})=>!data.some(b=>b.id===bill.id&&b.payment_status===state&&receiptKeys.filter(k=>k!=='paid_at'&&k!=='payment_status').every(k=>b[k]===bill[k])))){progress.textContent='確認した状態と最新の一覧が一致しません。続ける前に月謝を読み直してください。';return;}
   fetched=month;bills=data;pairs=availablePairs;visible=limit;
   progress.textContent='最新の一覧を表示しました。';
  }catch{
   if(active()&&select.value===month)progress.textContent='一覧を再取得できませんでした。確認結果は上に表示されています。「月謝を読み込む」で再確認してください。';
  }
 }""")
replace("resolved(b.payment_status==='unpaid'?'paid':'unpaid',false,b);","await resolved(b.payment_status==='unpaid'?'paid':'unpaid',false,b,month,visible);")
replace("""clear();status.textContent='2人分の支払いを確認済みにしました。月謝を読み直してください。';
   for(const b of group)status.append(el('p',b.name+'：'+yen(b.amount)+' ／ 支払い確認済み'));""","""const limit=visible;clear();status.textContent='2人分の支払いを確認済みにしました。';
   for(const b of group)status.append(el('p',b.name+'：'+yen(b.amount)+' ／ 支払い確認済み'));
   await reloadAfterReceipt175(month,limit,group.map(b=>({bill:b,state:'paid'})));""")
replace("else status.append(el('p','続ける場合は月謝を読み直してください。'));","else await reloadAfterReceipt175(month,40,latest.map(b=>({bill:b,state:b.payment_status})));")
replace("""function resolved(state,observed,bill){
  // The exact confirmation timestamp is not in an RPC response. Reload before any subsequent write.
  clear();
  status.textContent=observed
   ? '現在の表示は「'+labels[state]+'」です。続ける場合は月謝を読み直してください。'
   : (state==='paid'?'支払いを確認済みにしました。':'支払い確認を取り消しました。')+' 続ける場合は月謝を読み直してください。';""","""async function resolved(state,observed,bill,month,limit){
  // The list refresh is a read only; pending outcomes still require explicit exact-ID checks.
  clear();
  status.textContent=observed
   ? '現在の表示は「'+labels[state]+'」です。'
   : (state==='paid'?'支払いを確認済みにしました。':'支払い確認を取り消しました。');""")
replace("status.lastElementChild.style.display='block';\n  }\n }","status.lastElementChild.style.display='block';\n  }\n  await reloadAfterReceipt175(month,limit,[{bill,state}]);\n }")
replace("resolved(current.payment_status,true,bill);","await resolved(current.payment_status,true,bill,month,40);")
new=dist/'coach-fee-receipts-175.mjs';assert not new.exists();new.write_text(s)
s=p.read_text()
replace("import('./coach-fee-receipts-v1.mjs')","import('./coach-fee-receipts-175.mjs')")
replace('更新174','更新175');p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'js',hashlib.sha256(new.read_bytes()).hexdigest())
