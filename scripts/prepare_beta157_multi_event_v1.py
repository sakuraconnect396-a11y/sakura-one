"""Beta156 -> beta157 coach athlete event multi-select, existing text column preserved."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
p=dist/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='fa1ec859780b6499f430b0db5047c2671d9f9d30617d6fd1e516d2e3494b72ad'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:80],s.count(a))
 s=s.replace(a,b)
replace('<label>学年<input id="grade21" maxlength="50" placeholder="例：中学1年"></label>','<label>学年・所属区分<select id="grade21" aria-label="学年・所属区分"><option value="">未設定</option></select></label>')
replace('<label>種目<input id="event21" maxlength="100" placeholder="例：1500m"></label>','''<fieldset id="athleteEventPicker157"><legend>種目（複数選択可）</legend><input type="hidden" id="event21"><p id="athleteEventChosen157" role="status">未設定</p><details id="athleteEventChoices157"><summary>種目を選ぶ</summary><div id="athleteEventGroups157"></div><label>その他の種目<input id="athleteEventCustom157" maxlength="40" placeholder="一覧にない種目"></label><button type="button" class="soft" id="athleteEventAdd157">追加する</button></details><p id="athleteEventStatus157" role="status"></p></fieldset>''')
code=r'''// Single-select grade with a canonical display; preserve the exact original
// value when the user has not selected a different grade.
const athleteGradeGroups157=[
 ['小学生',Array.from({length:6},(_,n)=>'小学'+(n+1)+'年生')],
 ['中学生',Array.from({length:3},(_,n)=>'中学'+(n+1)+'年生')],
 ['高校生',Array.from({length:3},(_,n)=>'高校'+(n+1)+'年生')],
 ['大学生',Array.from({length:4},(_,n)=>'大学'+(n+1)+'年生')],
 ['高専・専門学校',['高専1年生','高専2年生','高専3年生','高専4年生','高専5年生','専門学校1年生','専門学校2年生','専門学校3年生','専門学校4年生']],
 ['その他',['未就学児','大学院生','一般','実業団','マスターズ','その他']]
];
const athleteGradeKnown157=new Set(athleteGradeGroups157.flatMap(g=>g[1]));
function profileGrade157(value){
 const raw=String(value??'').trim();if(!raw)return '';
 const n=raw.normalize('NFKC').replace(/\s+/g,'');
 const m=n.match(/^(小学校?|小|中学校?|中|高校|高等学校|高|大学|大|高専|専門学校)([1-6])(?:年生?|生)?$/);
 if(m){const group=({'小学校':'小学','小学':'小学','小':'小学','中学校':'中学','中学':'中学','中':'中学','高校':'高校','高等学校':'高校','高':'高校','大学':'大学','大':'大学','高専':'高専','専門学校':'専門学校'})[m[1]];
  const result=group+m[2]+'年生';if(athleteGradeKnown157.has(result))return result;}
 return athleteGradeKnown157.has(n)?n:raw;
}
let athleteGradeOriginal157='',athleteGradeInitial157='';
function setAthleteGrade157(value){
 athleteGradeOriginal157=String(value??'');athleteGradeInitial157=profileGrade157(value);
 const picker=$('grade21');picker.replaceChildren(new Option('未設定',''));
 for(const [title,values] of athleteGradeGroups157){const group=document.createElement('optgroup');group.label=title;
  for(const v of values)group.append(new Option(v,v));picker.append(group);}
 if(athleteGradeInitial157&&!athleteGradeKnown157.has(athleteGradeInitial157)){const group=document.createElement('optgroup');group.label='登録済み（その他）';group.append(new Option(athleteGradeInitial157,athleteGradeInitial157));picker.append(group);}
 picker.value=athleteGradeInitial157;
}
function selectedAthleteGrade157(){const selected=$('grade21').value;return (selected===athleteGradeInitial157?athleteGradeOriginal157:selected)||null}
// Athlete profile events: no schema/data rewrite. Preserve exact stored legacy
// text when no actual selection changes (existing metric scope is exact).
const athleteEventGroups157=[
 ['短距離',['50m','60m','80m','100m','150m','200m','300m','400m']],
 ['中距離・長距離',['600m','800m','1000m','1500m','2000m','3000m','5000m','10000m']],
 ['ハードル・障害物',['60mH','80mH','100mH','110mH','300mH','400mH','2000mSC','3000mSC']],
 ['リレー',['4×100mR','4×200mR','4×400mR','4×800mR']],
 ['跳躍',['走幅跳','三段跳','走高跳','棒高跳']],
 ['投てき',['砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ソフトボール投']],
 ['混成競技',['三種競技','四種競技','五種競技','七種競技','八種競技','十種競技']],
 ['ロード・駅伝・競歩',['5km','10km','ハーフマラソン','マラソン','ロードレース','駅伝','クロスカントリー','3000mW','5000mW','10000mW','20km競歩','35km競歩','競歩']]
];
const athleteEventKnown157=new Set(athleteEventGroups157.flatMap(g=>g[1]));
function canonicalProfileEvent157(v){
 const raw=String(v??'').trim(),n=raw.normalize('NFKC');
 let c=n.replace(/^(\d+)\s*m\s*(h|sc|w)?$/i,(_,d,x)=>d+'m'+(x||'').toUpperCase());
 if(/^\d+$/.test(n)&&athleteEventKnown157.has(n+'m'))c=n+'m';
 c=c.replace(/^4\s*[xX×]\s*(\d+)\s*m\s*r?$/i,(_,d)=>'4×'+d+'mR');
 const alias={'走り幅跳び':'走幅跳','走幅跳び':'走幅跳','走り高跳び':'走高跳','走高跳び':'走高跳','三段跳び':'三段跳','棒高跳び':'棒高跳','砲丸投げ':'砲丸投','円盤投げ':'円盤投','ハンマー投げ':'ハンマー投','やり投げ':'やり投','ハーフ':'ハーフマラソン','フルマラソン':'マラソン'};
 c=alias[c]||c;return athleteEventKnown157.has(c)?c:raw;
}
function profileEventNames157(value){
 const raw=String(value??'').normalize('NFKC').trim();
 if(!raw)return [];
 const normalized=raw.replace(/(\d+)\s*m\s*(sc|h|w)\b/gi,(_,n,x)=>n+'m'+x.toUpperCase());
 const dots=normalized.replace(/(\d{3,5}m?)\.(?=\d{3,5}(?:m|[.・、,;／/|\s]|$))/gi,'$1・');
 const pieces=dots.split(/[・、,;／/|\n]+/u).flatMap(part=>{
  const trimmed=part.trim(),words=trimmed.split(/\s+/);
  return words.length>1&&words.every(w=>athleteEventKnown157.has(canonicalProfileEvent157(w)))?words:[trimmed];
 });
 return [...new Set(pieces.map(canonicalProfileEvent157).filter(Boolean))];
}
function displayProfileEvents157(value){return profileEventNames157(value).join('・');}
let athleteEventOriginal157='',athleteEventInitial157=[],athleteEventSelected157=new Set(),athleteEventCustoms157=new Set();
function refreshAthleteEvent157(){
 const selected=[...athleteEventSelected157];
 const same=selected.length===athleteEventInitial157.length&&athleteEventInitial157.every(x=>athleteEventSelected157.has(x));
 const text=same?athleteEventOriginal157:selected.join('、');
 $('event21').value=text;
 $('athleteEventChosen157').textContent=selected.length?selected.join(' ・ '):'未設定';
 $('athleteEventChoices157').querySelector(':scope > summary').textContent=selected.length?'種目を選ぶ（'+selected.length+'種目選択中）':'種目を選ぶ';
 if(!same&&text.length>100)$('athleteEventStatus157').textContent='種目は合計100文字以内にしてください。選択を減らしてください。';
 else $('athleteEventStatus157').textContent='';
}
function drawAthleteEvent157(){
 const root=$('athleteEventGroups157');root.replaceChildren();
 const groups=[...athleteEventGroups157];
 if(athleteEventCustoms157.size)groups.push(['登録済み・その他',[...athleteEventCustoms157]]);
 for(const [name,options] of groups){
  const group=document.createElement('details'),heading=document.createElement('summary'),grid=document.createElement('div');
  heading.textContent=name;grid.className='eventGrid157';group.append(heading,grid);
  group.open=options.some(v=>athleteEventSelected157.has(v))||(!athleteEventSelected157.size&&name==='中距離・長距離');
  for(const value of options){
   const label=document.createElement('label'),check=document.createElement('input');
   check.type='checkbox';check.value=value;check.checked=athleteEventSelected157.has(value);check.disabled=!!athleteWriteV1;
   check.setAttribute('aria-label',value);label.append(check,document.createTextNode(value));
   label.className='eventChoice157';label.dataset.selected=String(check.checked);
   check.onchange=()=>{
    if(athleteWriteV1){check.checked=athleteEventSelected157.has(value);return;}
    if(check.checked)athleteEventSelected157.add(value);else athleteEventSelected157.delete(value);
    label.dataset.selected=String(check.checked);refreshAthleteEvent157();
   };grid.append(label);
  }root.append(group);
 }
 $('athleteEventAdd157').disabled=!!athleteWriteV1;refreshAthleteEvent157();
}
function setAthleteEvent157(value){
 athleteEventOriginal157=String(value??'');athleteEventInitial157=profileEventNames157(value);
 athleteEventSelected157=new Set(athleteEventInitial157);athleteEventCustoms157=new Set(athleteEventInitial157.filter(x=>!athleteEventKnown157.has(x)));
 $('athleteEventChoices157').open=false;$('athleteEventCustom157').value='';drawAthleteEvent157();
}
$('athleteEventCustom157').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();$('athleteEventAdd157').click();}};
$('athleteEventAdd157').onclick=()=>{
 if(athleteWriteV1)return;
 const input=$('athleteEventCustom157'),value=canonicalProfileEvent157(input.value);
 if(!value)return;
 if(profileEventNames157(value).length!==1){$('athleteEventStatus157').textContent='その他は1種目ずつ追加してください。';return;}
 if(!athleteEventKnown157.has(value))athleteEventCustoms157.add(value);
 athleteEventSelected157.add(value);input.value='';drawAthleteEvent157();$('athleteEventChoices157').open=true;
};
'''
replace('let editingStatus142=null;',code+'\nlet editingStatus142=null;')
replace("for(const field of $('form21').querySelectorAll('input,select'))field.disabled=!!pending;","for(const field of $('form21').querySelectorAll('input,select'))field.disabled=!!pending;$('athleteEventAdd157').disabled=!!pending;")
replace("editing=null;editingStatus142=null;athleteWriteV1=null;$('form21').reset();$('writeStatus21').textContent='';","editing=null;editingStatus142=null;athleteWriteV1=null;$('form21').reset();setAthleteGrade157('');setAthleteEvent157('');$('writeStatus21').textContent='';")
replace("$('event21').value=athlete.event||'';","setAthleteEvent157(athlete.event||'');")
replace("$('grade21').value=athlete.grade||'';","setAthleteGrade157(athlete.grade||'');")
replace("grade:$('grade21').value.trim()||null","grade:selectedAthleteGrade157()")
replace("event:$('event21').value.trim()||null","event:$('event21').value||null")
replace("  if(!data.name)return;","  if(!data.name)return;\n  if(data.event!==athleteEventOriginal157&&data.event?.length>100){status.textContent='種目は合計100文字以内にしてください。';return;}")
replace("return !values.size||(key==='locations155'?athlete.locations155.some(v=>values.has(v)):values.has(athlete[key]??''));","return !values.size||(key==='locations155'?athlete.locations155.some(v=>values.has(v)):key==='event'?(profileEventNames157(athlete.event).length?profileEventNames157(athlete.event):['']).some(v=>values.has(v)):key==='grade'?values.has(profileGrade157(athlete.grade)):values.has(athlete[key]??''));")
replace("key==='locations155'?athlete.locations155:[athlete[key]??'']","key==='locations155'?athlete.locations155:key==='event'?(profileEventNames157(athlete.event).length?profileEventNames157(athlete.event):['']):key==='grade'?[profileGrade157(athlete.grade)]:[athlete[key]??'']")
replace('raceNames040(a.event).some(v=>chosen.includes(v))','profileEventNames157(a.event).some(v=>chosen.includes(v))')
replace("raceNames040(athlete.event).join('・')","displayProfileEvents157(athlete.event)")
replace("[athlete.name,athlete.grade,athlete.event].filter(Boolean).join(' ／ ')","[athlete.name,athlete.grade,displayProfileEvents157(athlete.event)].filter(Boolean).join(' ／ ')")
replace("athlete.event,labels21[athlete.status]","displayProfileEvents157(athlete.event),labels21[athlete.status]")
# Public input form initialization: reset on login/team switch as before.
style='''<style id="athleteEvents157">
#athleteEventPicker157{min-width:0;border:1px solid #e5d3dd;border-radius:12px;padding:10px;margin:10px 0 18px}
#athleteEventPicker157 legend{font-weight:700;color:#4c3b45}
#athleteEventChosen157{margin:4px 0 8px;overflow-wrap:anywhere;font-size:.95rem;font-weight:600;color:#84244b}
#athleteEventPicker157 details{margin:5px 0;padding:0 0 5px;border:1px solid #ebdbe4;border-radius:10px;background:#fff}
#athleteEventPicker157 summary{min-height:44px;padding:10px;font-weight:700;color:#84244b;box-sizing:border-box;background:#fff3f8;border-radius:10px}
#athleteEventGroups157{padding:6px}
#athleteEventPicker157 .eventGrid157{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;padding:6px}
#athleteEventPicker157 label.eventChoice157{display:flex;gap:6px;align-items:center;min-width:0;min-height:44px;margin:0;padding:6px;border:1px solid #e7d5df;border-radius:9px;font-size:.86rem;line-height:1.3;overflow-wrap:anywhere}
#athleteEventPicker157 label.eventChoice157[data-selected=true]{background:#faeaf1;border-color:#c64b85;color:#84244b;font-weight:700}
#athleteEventPicker157 input[type=checkbox]{flex:0 0 1.15rem;width:1.15rem;height:1.15rem;min-height:0;min-width:0;padding:0;margin:0;accent-color:#ae245d}
#athleteEventPicker157 #athleteEventChoices157>label{margin:6px;padding:0 6px}
#athleteEventPicker157 #athleteEventAdd157{margin:6px;min-height:44px}
#athleteEventStatus157:empty{display:none}
#athleteEventStatus157{color:#a80f42;font-size:.88rem}
</style>'''
replace('</head>',style+'</head>')
replace('更新156','更新157')
p.write_text(s)
