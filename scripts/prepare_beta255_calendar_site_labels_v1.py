"""Exact β254 -> β255 compact site-aware calendar labels, no data/permission changes."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='261676117ab99a5f8ea4f697f4513bb00760c0d40941f24750a5f9f218febe2c'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新254）','（更新255）')
rep("function calendarEventPreview251(button,rows,date){", """// Shorten a class suffix only if it cannot confuse two site names.
function calendarSiteLabel255(name,names){
 const text=String(name||'').trim();
 const short=text.replace(/クラス$/,'').trim();
 if(!short||short===text)return text;
 return [...names.values()].some(other=>other!==name&&String(other).trim().replace(/クラス$/,'').trim()===short)?text:short;
}
function calendarEventPreview251(button,rows,date,siteNames=null){""")
rep("  items.push({name:Array.from(name).slice(0,120).join(''),time});",
    """  const siteId=siteNames&&(r.kind||r.event_type)==='practice'&&r.calendar_location_id&&siteNames.has(r.calendar_location_id)?r.calendar_location_id:null;
  const site=siteId?siteNames.get(siteId):'',siteLabel=site?calendarSiteLabel255(site,siteNames):'';
  items.push({name:Array.from(name).slice(0,120).join(''),time,siteId,site,siteLabel});""")
rep(" if(!items.length)return;\n items.sort((a,b)=>(a.time||'99:99').localeCompare(b.time||'99:99')||a.name.localeCompare(b.name,'ja'));",
    " if(!items.length)return [];\n items.sort((a,b)=>(a.time||'99:99').localeCompare(b.time||'99:99')||a.name.localeCompare(b.name,'ja'));")
rep(" const title=scheduleElement037('span',first.name);title.dataset.previewTitle251='';title.title=first.name;preview.append(title);",
    """ const genericPractice=/^(?:練習|定例練習|通常練習|練習（自動）)$/.test(first.name);
 const caption=first.siteLabel?(genericPractice?first.siteLabel:first.name.includes(first.siteLabel)?first.name:first.siteLabel+' '+first.name):first.name;
 const title=scheduleElement037('span',caption);title.dataset.previewTitle251='';title.title=[first.site,first.name].filter(Boolean).join(' ／ ');preview.append(title);""")
rep(" button.setAttribute('aria-label',(button.getAttribute('aria-label')||date)+' ／ 予定：'+items.slice(0,3).map(x=>[x.time,x.name].filter(Boolean).join(' ')).join('、')+(items.length>3?'、ほか'+(items.length-3)+'件':'')+'。日付を押して詳細を確認');\n}",
    """ button.setAttribute('aria-label',(button.getAttribute('aria-label')||date)+' ／ 予定：'+items.slice(0,3).map(x=>[x.time,x.site,x.name].filter(Boolean).join(' ')).join('、')+(items.length>3?'、ほか'+(items.length-3)+'件':'')+'。日付を押して詳細を確認');
 return items;
}""")
rep("""   const regular=onDate105(date);
   if(regular.length){
    const badge=scheduleElement037('small',coach?(person.select.value?'通う日':'練習'):'練習日');badge.className='siteDay105';button.append(badge);
    button.setAttribute('aria-label',button.getAttribute('aria-label')+' 練習曜日 '+regular.map(l=>l.name).join('・'));
   }""",
    """   const regular=onDate105(date);
   let regularBadge=null;
   if(regular.length){
    regularBadge=scheduleElement037('small');regularBadge.className='siteDay105';regularBadge.dataset.practiceSites255='';button.append(regularBadge);
    button.setAttribute('aria-label',button.getAttribute('aria-label')+(coach&&person.select.value?' 通う日 ':' 練習曜日 ')+regular.map(l=>l.name).join('・'));
   }""")
rep("   if(calendarVerified222())calendarEventPreview251(button,events,date);",
    """   const previewItems=calendarVerified222()?calendarEventPreview251(button,events,date,locationNames):[];
   // The visible first registered practice already has its site in its title.
   // Keep other real sites, including a second practice at a different site.
   const otherSites=new Map(regular.map(l=>[l.id,l.name]));
   for(const item of previewItems)if(item.siteId)otherSites.set(item.siteId,item.site);
   if(previewItems[0]?.siteId)otherSites.delete(previewItems[0].siteId);
   if(otherSites.size){
    if(!regularBadge){regularBadge=scheduleElement037('small');regularBadge.className='siteDay105';regularBadge.dataset.practiceSites255='';const preview=button.querySelector('[data-calendar-preview251]');if(preview)preview.before(regularBadge);else button.append(regularBadge);}
    regularBadge.replaceChildren(...[...otherSites.values()].map(name=>{const site=scheduleElement037('span',calendarSiteLabel255(name,locationNames));site.className='calendar-site-name255';return site;}));
    regularBadge.title=[...otherSites.values()].join('・');
   }else regularBadge?.remove();
""".rstrip())
rep("「通う日」は現在の曜日設定です。チーム共通予定・過去の実績は別に表示します。","拠点名は現在の通う曜日です。チーム共通予定・過去の実績は別に表示します。")
rep("「練習日」は所属拠点の活動日、「通う日」は自分が参加する曜日です。日付をタップすると予定ごとの出欠を確認できます。","拠点名で練習日を表示します。「通う日」は自分が参加する曜日です。予定名を押すと出欠・詳細を確認できます。")
rep("日付を押すと予定を追加、予定名を押すと詳細を確認できます。","日付を押すと予定を追加、拠点名・予定名を押すと詳細を確認できます。")
rep('</style></head>','''</style><style id="calendarSiteLabels255Style">
#cloud20 #seasonSchedule037 .schedule-grid037 .siteDay105[data-practice-sites255]{display:block;overflow-wrap:anywhere;line-height:1.3;font-size:.72rem;font-weight:700}
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-site-name255{display:block;overflow-wrap:anywhere;line-height:1.35}
#cloud20 #seasonSchedule037 .schedule-grid037 [aria-pressed="true"] .siteDay105[data-practice-sites255]{color:inherit}
</style></head>''')
p.write_text(h)
