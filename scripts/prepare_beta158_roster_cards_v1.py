"""Beta157 to compact roster cards, grouped by grade/competition category."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='96ed4a325dff8095aee4a80a970b8f41c74b8779a50c01ba6ba38936c871b84f'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
replace('<button type="button" id="eventOpenAthleteRegistrationV1" class="soft">選手登録を開く</button><form id="form21" tabindex="-1" aria-label="選手登録">','<button type="button" id="eventOpenAthleteRegistrationV1" class="soft" aria-expanded="false" aria-controls="form21">選手登録を開く</button><form id="form21" tabindex="-1" aria-label="選手登録" hidden>')
replace('<label>氏名で検索<input id="athleteNameFilter30" type="search" autocomplete="off"></label>','''<div class="rosterSearch158"><label>氏名で検索<input id="athleteNameFilter30" type="search" autocomplete="off"></label><label>まとめ方<select id="rosterGrouping158" aria-label="まとめ方"><option value="list">一覧</option><option value="grade" selected>学年別</option><option value="gender">男女別</option><option value="both">男女＋学年別</option></select></label></div>''')
replace('学年・種目・在籍・所属拠点・アカウント連携で絞り込む','男女・学年・種目・在籍・拠点・連携で絞り込む')
# Preserve the existing status sections. Move existing cards, not cloned
# editors, so async invite/location/exit guards retain their identity.
replace('groups.set(key,{title,heading,rows,empty});','groups.set(key,{title,section,heading,rows,empty,subgroups:[]});')
replace("const athleteFacets30=[\n  {key:'grade',label:'学年'},","const athleteFacets30=[\n  {key:'competition_category',label:'競技区分（男女）'},\n  {key:'grade',label:'学年'},")
grouping="""const rosterGender158=a=>({male:'男子',female:'女子'}[a.competition_category]||'競技区分未設定');
function rosterGrade158(a){return profileGrade157(a.grade)||'学年未設定';}
function rebuildRosterGroups158(){
 const mode=$('rosterGrouping158').value;
 const groups=athleteGradeGroups157.flatMap(x=>x[1]);
 const collator=new Intl.Collator('ja',{numeric:true});
 const genderRank=x=>x==='男子'?0:x==='女子'?1:2;
 const gradeRank=x=>groups.includes(x)?groups.indexOf(x):groups.length+(x==='学年未設定'?1:0);
 for(const [status,g] of athleteGroups30){
  const matches=athleteCards30.filter(x=>athleteSection30(x.athlete.status)===status);
  const fragment=document.createDocumentFragment();g.subgroups=[];
  if(mode==='list'){for(const x of matches)fragment.append(x.card);}
  else{
   const grouped=new Map();
   for(const x of matches){
    const gender=rosterGender158(x.athlete),grade=rosterGrade158(x.athlete);
    const key=mode==='grade'?JSON.stringify([grade]):mode==='gender'?JSON.stringify([gender]):JSON.stringify([gender,grade]);
    if(!grouped.has(key))grouped.set(key,{gender,grade,title:mode==='grade'?grade:mode==='gender'?gender:gender+' ／ '+grade,items:[]});
    grouped.get(key).items.push(x);
   }
   const ordered=[...grouped.values()].sort((a,b)=>(mode==='gender'||mode==='both'?genderRank(a.gender)-genderRank(b.gender):0)||(mode!=='gender'?gradeRank(a.grade)-gradeRank(b.grade)||collator.compare(a.grade,b.grade):0));
   for(const entry of ordered){
    const section=document.createElement('section'),head=document.createElement('h4'),rows=document.createElement('div');
    section.className='rosterSubgroup158';section.dataset.rosterGroup158=entry.title;head.className='rosterGroupHeading158';head.textContent=entry.title;section.append(head,rows);
    for(const x of entry.items)rows.append(x.card);
    fragment.append(section);g.subgroups.push({section,head,title:entry.title,items:entry.items});
   }
  }
  g.rows.replaceChildren(fragment);
 }
}
$('rosterGrouping158').onchange=()=>{rebuildRosterGroups158();applyAthleteFilters30();};
"""
replace('function selectedAthleteFacets30(){',grouping+'\nfunction selectedAthleteFacets30(){')
replace("for(const [key,{title,heading,empty}] of athleteGroups30){\n    const n=visible.get(key)??0;\n    heading.textContent=title+'（'+n+'名）';\n    empty.hidden=n>0;\n    empty.textContent=n?'':hasFilters?'絞り込みに該当する選手はいません。':'取得した一覧に該当する選手はいません。';\n  }","""for(const [key,{title,section,heading,empty,subgroups}] of athleteGroups30){
    const n=visible.get(key)??0;
    heading.textContent=title+'（'+n+'名）';section.hidden=n===0;empty.hidden=true;
    for(const sub of subgroups){const count=sub.items.filter(x=>!x.card.hidden).length;sub.section.hidden=count===0;sub.head.textContent=sub.title+'（'+count+'名）';}
  }""")
replace("key==='status'?(labels21[value]??value):key.endsWith('Link154')","key==='status'?(labels21[value]??value):key==='competition_category'?({male:'男子',female:'女子'}[value]||'未設定'):key.endsWith('Link154')")
replace("    paintRosterLinks154();paintLocations155();renderAthleteFilters30();","    rebuildRosterGroups158();paintRosterLinks154();paintLocations155();renderAthleteFilters30();")
# Keep existing card identity and all operations; group secondary management.
replace("""      card.className='item';
      const name=document.createElement('p');
      name.textContent=[athlete.name,athlete.grade,({male:'男子',female:'女子'}[athlete.competition_category]||'競技区分未設定'),displayProfileEvents157(athlete.event),labels21[athlete.status]].filter(Boolean).join(' ／ ');""","""      card.className='item rosterCard158';
      const heading=document.createElement('div'),identity=document.createElement('div'),name=document.createElement('h4'),meta=document.createElement('p');
      heading.className='rosterCardHeading158';identity.className='rosterIdentity158';name.textContent=athlete.name;
      meta.className='rosterMeta158';meta.textContent=[rosterGrade158(athlete),rosterGender158(athlete),displayProfileEvents157(athlete.event)||'種目未設定'].join(' ／ ');
      const badge=document.createElement('span');badge.className='rosterState158';badge.dataset.rosterState158=athlete.status;badge.textContent=labels21[athlete.status];
      identity.append(name,meta,badge);heading.append(identity);""")
replace("        $('form21').scrollIntoView({block:'start'});","        setRegistrationOpen158(true);$('form21').scrollIntoView({block:'start'});")
replace("      const inviteActions=document.createElement('div');\n      const inviteCodes","      heading.append(edit);const inviteActions=document.createElement('div');inviteActions.className='rosterInvite158';\n      const inviteCodes")
replace("individual.className='item';const individualTitle","individual.className='rosterIndividual158';const individualTitle")
replace("card.append(name,locationBox,linkBox,edit,individual,inviteActions,inviteCodes,inviteStatus);appendAthleteLocations58(card,team,athlete,generation,refreshLocations155);\n      appendExitImpactV1(card,team,athlete,generation);","""card.append(heading,locationBox,linkBox,individual);
      const tools=document.createElement('details'),toolsHead=document.createElement('summary'),toolsBody=document.createElement('div');
      tools.className='rosterTools158';toolsHead.textContent='招待・所属・手続き';toolsBody.className='rosterToolsBody158';tools.append(toolsHead,toolsBody);
      toolsBody.append(inviteActions,inviteCodes,inviteStatus);card.append(tools);
      appendAthleteLocations58(toolsBody,team,athlete,generation,refreshLocations155);
      appendExitImpactV1(card,team,athlete,generation);const exit=card.querySelector('[data-exit-impact]');if(exit)toolsBody.append(exit);
      tools.addEventListener('toggle',()=>{if(!tools.open)exit?.closeExitImpact();});""")
# Existing location choices: visible native checkbox, row layout and status.
replace("summary.textContent='所属拠点の設定';box.append(summary,body);card.append(box);","summary.textContent='所属拠点の設定';box.className='rosterLocationEdit158';box.append(summary,body);card.append(box);")
replace("cb.type='checkbox';cb.checked=chosen.has(loc.id);inputs.set(loc.id,cb);","cb.type='checkbox';label.className='rosterLocationChoice158';cb.setAttribute('aria-label',loc.name);cb.checked=chosen.has(loc.id);inputs.set(loc.id,cb);")
replace("save.type='button';save.textContent='所属拠点を更新';save.disabled=true;msg.setAttribute('role','status');","save.type='button';save.className='primary rosterLocationSave158';save.textContent='所属拠点を更新';save.disabled=true;msg.className='rosterLocationStatus158';msg.setAttribute('role','status');")
# Registration form previously always visible despite its 'open' button.
replace('function athleteWriteControlsV1(){','''let registrationOpen158=false;
function setRegistrationOpen158(value){
 registrationOpen158=!!value||!!athleteWriteV1;
 const form=$('form21'),button=$('eventOpenAthleteRegistrationV1');
 form.hidden=!registrationOpen158||$('manage45').dataset.cloudTab!=='admin';
 button.setAttribute('aria-expanded',String(registrationOpen158));
 button.textContent=registrationOpen158?'選手登録・編集を閉じる':editing?'選手の編集を開く':'選手登録を開く';
 button.disabled=!!athleteWriteV1;
}
function athleteWriteControlsV1(){''')
replace(" $('verifyAthlete21').hidden=pending?.phase!=='verify';"," $('verifyAthlete21').hidden=pending?.phase!=='verify';setRegistrationOpen158(registrationOpen158);")
replace("$('cancel21').hidden=true;athleteWriteControlsV1();","$('cancel21').hidden=true;setRegistrationOpen158(false);athleteWriteControlsV1();")
replace(" if(!admin)for(const panel of $('list21').querySelectorAll('[data-coach-individual-v1]'))"," setRegistrationOpen158(registrationOpen158);\n if(!admin)for(const panel of $('list21').querySelectorAll('[data-coach-individual-v1]'))")
replace(" chooseCloudTab49('admin');const registration=$('form21');\n registration.focus({preventScroll:true});registration.scrollIntoView({block:'start'});"," if($('manage45').dataset.cloudTab==='admin'&&registrationOpen158&&!athleteWriteV1){setRegistrationOpen158(false);return;}\n chooseCloudTab49('admin');setRegistrationOpen158(true);const registration=$('form21');\n registration.focus({preventScroll:true});registration.scrollIntoView({block:'start'});")
style="""<style id="rosterCards158">
#cloud20 .rosterSearch158{display:grid;grid-template-columns:1fr;gap:6px}
#cloud20 .rosterSearch158 label{margin:0;font-size:.9rem;font-weight:600}
#cloud20 #athleteFilters30{border:1px solid #e8d4df;border-radius:14px;background:#fff;padding:10px;margin:10px 0}
#list21 .rosterCard158{border:1px solid #ead8e2;border-radius:15px;background:#fff;padding:12px;margin:8px 0;min-width:0;box-sizing:border-box;box-shadow:0 2px 9px #4e16380a}
#list21 .rosterCardHeading158{display:flex;align-items:flex-start;justify-content:space-between;gap:8px}
#list21 .rosterIdentity158{flex:1;min-width:0}
#list21 .rosterIdentity158 h4{color:#281622;font-size:1.12rem;line-height:1.35;margin:0 0 5px;overflow-wrap:anywhere}
#list21 .rosterMeta158{font-size:.86rem;line-height:1.45;color:#5d4c56;margin:0 0 5px;overflow-wrap:anywhere}
#list21 .rosterState158{font-size:.78rem;border-radius:6px;padding:3px 7px;background:#f0f0f0;color:#514951;display:inline-block}
#list21 .rosterState158[data-roster-state158=active]{background:#e5f4e9;color:#24613a}
#list21 .rosterState158[data-roster-state158=paused]{background:#fff1df;color:#845014}
#list21 .rosterCardHeading158>button{margin:0;min-width:60px;min-height:44px;flex:0 0 auto;padding:8px 12px}
#list21 .rosterIndividual158,#list21 .rosterTools158{border:1px solid #ecd8e2;background:white;border-radius:10px;padding:0;margin:8px 0 0;box-shadow:none;min-width:0}
#list21 .rosterIndividual158>summary,#list21 .rosterTools158>summary,#list21 .rosterLocationEdit158>summary,#list21 .rosterToolsBody158>[data-exit-impact]>summary{min-height:44px;padding:10px;color:#84244b;font-weight:650;box-sizing:border-box;background:#fff3f8;border-radius:9px;overflow-wrap:anywhere}
#list21 .rosterToolsBody158{padding:8px}
#list21 .rosterInvite158{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
#list21 .rosterInvite158 button{font-size:.85rem;min-height:44px;white-space:normal;padding:8px 4px;margin:0;min-width:0}
#list21 .rosterToolsBody158>details{margin:8px 0;border:1px solid #ead8e2;border-radius:10px;padding:0}
#list21 .rosterToolsBody158>details>div{padding:5px}
#cloud20 #account20 label.rosterLocationChoice158{display:flex;align-items:center;justify-content:flex-start;gap:10px;border:1px solid #e6d6df;border-radius:8px;padding:8px;margin:5px 0;min-height:44px}
#cloud20 #account20 label.rosterLocationChoice158:has(input:checked){background:#faeaf2;border-color:#bd4c82;color:#84244b}
#cloud20 #account20 label:has(>input[type=checkbox]:not([hidden])){min-width:0;box-sizing:border-box}
#cloud20 #account20 label>input[type=checkbox]:not([hidden]){appearance:auto;order:0;flex:0 0 22px;width:22px;height:22px;min-width:22px;min-height:22px;margin:0 10px 0 0;padding:0;accent-color:#b32260}
#list21 .rosterLocationSave158{display:block;width:100%;min-height:44px;margin:8px 0}
#list21 .rosterLocationSave158:disabled{background:#ece8eb!important;color:#736871!important;opacity:1}
#list21 .rosterLocationStatus158:empty{display:none}
#list21 .rosterLocationStatus158{background:#fdf2f7;border-radius:9px;padding:8px;line-height:1.45;font-size:.85rem}
#list21 .rosterGroupHeading158{background:#f9eaf2;color:#7b2450;margin:12px 0 6px;padding:8px 10px;border-radius:9px;font-size:.95rem;line-height:1.45}
#form21{border:1px solid #ebd7e2;padding:12px;border-radius:14px;background:white;margin:8px 0}
#eventOpenAthleteRegistrationV1{width:100%;min-height:44px;background:#a82a64;color:white;margin:8px 0}
</style>"""
replace('</head>',style+'</head>');replace('更新157','更新158');p.write_text(s)
