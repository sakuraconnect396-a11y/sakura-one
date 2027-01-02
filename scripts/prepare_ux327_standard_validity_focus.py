"""Keep currently relevant competition standards visible; preserve historical details."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='fe8437997cb9e239effc1da68cb0c48699c005be5dc43ea11879a49766e9bdda':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("""  standardBox.append(scheduleElement037('h3','大会標準記録'));
  for(const entry of standards){""","""  standardBox.append(scheduleElement037('h3','大会標準記録'));
  // Group by the actual confirmed validity end, not fiscal-year labels.
  // Incomplete/invalid dates remain visible rather than being mistaken for history.
  const validStandardDateUx327=value=>{
   if(typeof value!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(value))return false;
   const time=Date.parse(value+'T00:00:00Z');
   return Number.isFinite(time)&&new Date(time).toISOString().slice(0,10)===value;
  };
  const pastStandardUx327=entry=>validStandardDateUx327(entry.valid_from)&&validStandardDateUx327(entry.valid_through)&&entry.valid_from<=entry.valid_through&&entry.valid_through<today;
  const oldStandardsUx327=standards.filter(pastStandardUx327);
  const compactStandardsUx327=standards.length>5&&oldStandardsUx327.length>0;
  const currentStandardsUx327=compactStandardsUx327?standards.filter(entry=>!pastStandardUx327(entry)):standards;
  const renderStandardUx327=(entry,parent)=>{""")
replace("""    row.append(scheduleButton037(reviewed?'出場条件の確認を取り消す':'地域・カテゴリー等の条件を確認済みにする',async()=>{
     try{""","""    row.append(scheduleButton037(reviewed?'出場条件の確認を取り消す':'地域・カテゴリー等の条件を確認済みにする',async()=>{
     if(!current()||!row.isConnected)return;
     try{""")
replace("""   standardBox.append(row);
  }
  if(!standards.length)standardBox.append(scheduleElement037('p','標準記録は未登録です。'));""","""   parent.append(row);
  };
  for(const entry of currentStandardsUx327)renderStandardUx327(entry,standardBox);
  if(compactStandardsUx327){
   if(!currentStandardsUx327.length)standardBox.append(scheduleElement037('p','現在有効・今後の標準記録はありません。'));
   else standardBox.append(scheduleElement037('p','有効期間終了を除く '+currentStandardsUx327.length+'件（全'+standards.length+'件）'));
   const history=document.createElement('details'),title=scheduleElement037('summary','有効期間が終了した標準記録（'+oldStandardsUx327.length+'件）'),body=scheduleElement037('div');
   history.dataset.standardHistoryUx327='';title.style.minHeight='44px';title.style.overflowWrap='anywhere';
   history.append(title,body);standardBox.append(history);
   history.ontoggle=()=>{
    body.replaceChildren();
    if(history.open&&current()&&history.isConnected)for(const entry of oldStandardsUx327)renderStandardUx327(entry,body);
   };
  }
  if(!standards.length)standardBox.append(scheduleElement037('p','標準記録は未登録です。'));""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
