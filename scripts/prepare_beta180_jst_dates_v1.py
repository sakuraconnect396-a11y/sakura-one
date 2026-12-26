"""Beta179 -> 180; existing cloud form dates and summary ranges use Japanese civil dates."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5ea77047814e0df097e8973c368680580ce9c41fa7c9bab296e4aafdb5764ef3'
def rep(old,new,count=1):
 global s
 assert s.count(old)==count,(old[:100],s.count(old))
 s=s.replace(old,new)
rep('（更新179）','（更新180）')
# Only these six cloud defaults formerly derived the civil day from the hardware timezone.
rep('plannerIso26(new Date())','trainingToday039()',6)
rep("function trainingToday039(){return new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date());}", """function trainingToday039(){return new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date());}
function trainingFiscalYear180(day=trainingToday039()){
 return Number(day.slice(0,4))-(Number(day.slice(5,7))<4?1:0);
}
function trainingMetricRange180(period,day=trainingToday039()){
 if(period==='week'){const from=familyShiftDayV1(day,-familyMondayOffsetV1(day));return {from,to:familyShiftDayV1(from,7)};}
 if(period==='year'){const year=Number(day.slice(0,4));return {from:String(year)+'-01-01',to:String(year+1)+'-01-01'};}
 const from=day.slice(0,7)+'-01';return {from,to:familyShiftMonthV1(from,1)};
}""")
rep("const date=new Date(),thisYear=date.getFullYear()-(date.getMonth()<3?1:0);", "const thisYear=trainingFiscalYear180();")
rep("const input=year.querySelector('input'),now=new Date();\n input.value=now.getFullYear()-(now.getMonth()<3?1:0);", "const input=year.querySelector('input');\n input.value=trainingFiscalYear180();")
rep("date.value=trainingToday039();date.max=date.value;const name=field('name','大会名');", "date.value=trainingToday039();date.max=date.value;date.addEventListener('focus',()=>{date.max=trainingToday039();});const name=field('name','大会名');")
rep("form.reset();date.value=trainingToday039();unit.onchange();", "form.reset();date.value=trainingToday039();date.max=date.value;unit.onchange();")
rep("const end=new Date(),start=new Date(end);start.setDate(start.getDate()-Number(period.value)+1);const dates=[];for(let d=new Date(start);d<=end;d.setDate(d.getDate()+1))dates.push(plannerIso26(d));", "const end=trainingToday039(),days=Number(period.value),dates=Array.from({length:days},(_,i)=>familyShiftDayV1(end,i-days+1));")
rep("    const now=new Date(),from=new Date(now.getFullYear(),now.getMonth(),1);\n    let to=new Date(now.getFullYear(),now.getMonth()+1,1);\n    if(period.value==='week'){from.setMonth(now.getMonth(),now.getDate()-((now.getDay()+6)%7));to=new Date(from);to.setDate(to.getDate()+7);}\n    if(period.value==='year'){from.setMonth(0,1);to=new Date(now.getFullYear()+1,0,1);}", "    const {from,to}=trainingMetricRange180(period.value);")
rep("    const now=new Date(),from=new Date(now.getFullYear(),now.getMonth(),1),to=new Date(now.getFullYear(),now.getMonth()+1,1);", "    const {from,to}=trainingMetricRange180('month');")
rep("p_from:plannerIso26(from),p_to:plannerIso26(to)","p_from:from,p_to:to",2)
p.write_text(s)
