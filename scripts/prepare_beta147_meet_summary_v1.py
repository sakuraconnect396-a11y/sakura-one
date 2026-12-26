"""Exact beta146 -> beta147 schedule presentation only."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='2f90221c3cbd87125eff3a94bf3a87f15c1044dec19ea591204262f6669ccf3f'
s=raw.decode()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('更新146）','更新147）')
replace('function scheduleElement037(tag,text){','''// beta147: presentation of the already-authorized monthly competition rows.
function meetDay147(value){
 if(typeof value!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(value))return null;
 const ms=Date.parse(value+'T00:00:00Z');
 return Number.isFinite(ms)&&new Date(ms).toISOString().slice(0,10)===value?ms/86400000:null;
}
function meetStatus147(row,today){
 const start=meetDay147(row.start_date),end=meetDay147(row.end_date),day=meetDay147(today);
 if(row.cancelled)return {order:3,label:'中止'};
 if(start===null||end===null||day===null||end<start)return {order:3,label:'日程を確認'};
 if(day>end)return {order:2,label:'日程終了'};
 if(day===start)return {order:0,label:'今日'};
 if(day>start)return {order:0,label:'予定期間中'};
 return {order:1,label:'大会まであと '+(start-day)+'日'};
}
function meetDate147(value,includeYear=false){
 if(meetDay147(value)===null)return '日付未設定';
 const d=new Date(value+'T00:00:00Z'),wd='日月火水木金土'[d.getUTCDay()];
 return (includeYear?d.getUTCFullYear()+'年':'')+(d.getUTCMonth()+1)+'/'+d.getUTCDate()+'（'+wd+'）';
}
function meetSummary147(row,today,scope){
 const summary=scheduleElement037('summary');summary.className='meet-summary147';
 const head=scheduleElement037('span');head.className='meet-head147';
 const sameYear=row.start_date.slice(0,4)===row.end_date.slice(0,4);
 const period=meetDate147(row.start_date,!sameYear)+(row.start_date===row.end_date?'':'〜'+meetDate147(row.end_date,!sameYear));
 const status=meetStatus147(row,today);
 const badge=scheduleElement037('span',status.label);badge.className='meet-status147';badge.dataset.state=String(status.order);
 head.append(scheduleElement037('span',period),badge);
 summary.append(head,scheduleElement037('strong',row.title));
 const desc=scheduleElement037('span');desc.className='meet-meta147';
 if(scope)desc.append(scheduleElement037('span',scope));
 if(row.discipline)desc.append(scheduleElement037('span','種目：'+row.discipline));
 if(row.goal)desc.append(scheduleElement037('span','目標：'+row.goal));
 if(row.location)desc.append(scheduleElement037('span','会場：'+row.location));
 if(desc.childElementCount)summary.append(desc);
 return summary;
}
function scheduleElement037(tag,text){''')
replace("   const meets=allVisible.filter(r=>r.kind==='competition'&&r.start_date<=iso(y,m+1,0)&&r.end_date>=iso(y,m,1));","""   const today=trainingToday039();
   const meets=allVisible.filter(r=>r.kind==='competition'&&r.start_date<=iso(y,m+1,0)&&r.end_date>=iso(y,m,1))
    .sort((a,b)=>meetStatus147(a,today).order-meetStatus147(b,today).order||a.start_date.localeCompare(b.start_date)||(a.start_time||'').localeCompare(b.start_time||'')||a.title.localeCompare(b.title,'ja'));""")
replace("   if(!meets.length)box.append(scheduleElement037('p','この月に表示する大会予定はありません。'));","""   if(!meets.length)box.append(scheduleElement037('p','この月に表示する大会予定はありません。'));
   else{
    const future=meets.filter(r=>meetStatus147(r,today).order<=1);
    const caption=scheduleElement037('p','これから・予定期間中 '+future.length+'件 ／ 日程終了・中止等 '+(meets.length-future.length)+'件。タップで詳細・出欠を確認できます。');
    caption.className='meet-count147';box.append(caption);
   }""")
replace("""    const period=r.start_date.slice(5).replace('-','/')+(r.end_date!==r.start_date?'〜'+r.end_date.slice(5).replace('-','/'):'');
    item.append(scheduleElement037('summary',period+' '+(r.cancelled?'中止 ／ ':'')+r.title));""","""    item.classList.add('meet-card147');
    const scope=r.common?(r.calendar_location_id?locationNames.get(r.calendar_location_id)||'指定拠点':'チーム共通'):(coach?people.get(r.athlete_id)||'個人予定':'個人予定');
    item.append(meetSummary147(r,today,scope));""")
css='''#cloud20 .meet-card147{border:1px solid #e6c7d5;border-radius:12px;background:#fff;margin:8px 0;overflow-wrap:anywhere}
#cloud20 .meet-summary147{padding:10px 12px;cursor:pointer;min-width:0}
#cloud20 .meet-summary147::marker{color:#9c164c}
#cloud20 .meet-head147{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:.85rem;color:#624553}
#cloud20 .meet-status147{display:inline-block;padding:4px 7px;border-radius:7px;font-weight:700;background:#f7e8f0;color:#8b164b}
#cloud20 .meet-status147[data-state="0"]{color:#11664b;background:#e7f3ed}
#cloud20 .meet-status147[data-state="2"],#cloud20 .meet-status147[data-state="3"]{color:#555;background:#eee}
#cloud20 .meet-summary147 strong{font-size:1rem;display:block;line-height:1.35;margin:6px 0}
#cloud20 .meet-meta147{display:flex;gap:4px 10px;flex-wrap:wrap;font-size:.85rem;color:#574754}
#cloud20 .meet-card147>div{padding:0 10px 8px}
#cloud20 .meet-count147{font-size:.85rem;color:#62515b;margin:8px 0}
'''
s=s.replace('</style>',css+'</style>',1)
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
