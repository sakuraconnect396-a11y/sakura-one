"""Beta130 -> beta131: cross-role labels, settings clarity and accessibility."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';index=dist/'index.html';sw=dist/'sw.js'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='0d2674339b35b6cfdc0779a0a93f808a287a0ca0c1ccba37a5e09cc62d646110'
assert digest(sw)=='b77c004814ad0f251a8d41ad610a35c6d58bc8b3683c7b0595e0e12fbb836f7b'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('.signed-in31 #cloudNote31{display:block}', '''.signed-in31:has(#manage45[data-cloud-tab=manage]:not([hidden])) #cloudNote31{display:block}
body.signed-in31 #status20[data-auth-ready=true]{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;margin:0;padding:0;border:0}
#cloud20 :is(button,input,select,textarea,summary,a):focus-visible{outline:3px solid #7f1748;outline-offset:2px}
#cloud20 :is(select,textarea,input:not([type=checkbox]):not([type=radio]):not([type=range])){min-width:0;max-width:100%;box-sizing:border-box}
#cloud20 #logout20{min-height:44px;margin:14px 0 8px;color:#70626b;border:1px solid #e6d9e1;background:#fff}
#cloud20 #settingsHeading131{margin:2px 0 10px;font-size:1.2rem;color:#84224b}
#cloud20 #teams20>p{display:flex;align-items:center;justify-content:space-between;gap:8px;min-width:0;margin:6px 0;padding:10px;border-radius:10px;border:1px solid #ead4df;background:#fff;overflow-wrap:anywhere}
#teams20 .teamName131{flex:1;min-width:0;font-weight:700;overflow-wrap:anywhere}
#teams20 .teamRole131{flex:none;color:#843150;background:#f8e4ed;font-size:.8rem;font-weight:700;border-radius:7px;padding:4px 7px}
#teams20 .teamSeparator131{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
#cloud20 #manage45[data-cloud-tab=records] #athletes21>label:has(#team21 option:only-child){display:none}
#cloud20 #member22 [data-member-heading-v1]{font-size:1.05rem;line-height:1.45;overflow-wrap:anywhere;margin:13px 0 7px}
#cloud20 #cloudNav49 button{min-height:48px}
''')
replace('<div id="manage45" hidden><button','<div id="manage45" hidden><h2 id="settingsHeading131" hidden>その他・アカウント設定</h2><button')
replace('<h2>招待コードで参加</h2><form id="join22">','<h2>招待コードでチームに参加</h2><p class="muted">コーチから受け取った招待コードを入力してください。</p><form id="join22">')
replace('<h2>所属チーム</h2><div id="teams20"></div>','<h2>参加しているチーム</h2><div id="teams20" aria-label="参加中のチームと役割"></div>')
replace("  document.body.classList.toggle('signed-in31',active);","  document.body.classList.toggle('signed-in31',active);\n  if(!active)delete $('status20').dataset.authReady;")
replace(" const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;"," const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;\n delete $('status20').dataset.authReady;")
replace(" showCloudTab49(rows.length?selected:'manage');\n return true;"," showCloudTab49(rows.length?selected:'manage');\n $('status20').dataset.authReady='true';\n return true;")
replace("""$('teams20').replaceChildren();for(const r of rows){const p=document.createElement('p');p.textContent=(r.teams?.name||'チーム名取得不可')+' ／ '+({coach:'コーチ',athlete:'選手',parent:'保護者'}[r.role]||r.role);$('teams20').append(p);}""","""$('teams20').replaceChildren();for(const r of rows){const p=document.createElement('p'),name=scheduleElement037('span',r.teams?.name||'チーム名を取得できませんでした'),separator=scheduleElement037('span',' ／ '),role=scheduleElement037('span',({coach:'コーチ',athlete:'選手',parent:'保護者'}[r.role]||'スタッフ'));name.className='teamName131';separator.className='teamSeparator131';role.className='teamRole131';p.append(name,separator,role);$('teams20').append(p);}""")
replace("const h=document.createElement('h3');h.textContent=r.teams.name+'：'+(r.role==='parent'?'お子さんの記録':'自分の記録');panel.append(h);","const h=document.createElement('h3');h.dataset.memberHeadingV1='';h.memberHeadingV1={team:r.teams.name,role:r.role};h.textContent=r.teams.name+'：'+(r.role==='parent'?'お子さんの記録':'自分の記録');panel.append(h);")
replace("function updateMemberTab035(panel,tab){","""function updateMemberTab035(panel,tab){
 for(const heading of panel.querySelectorAll('[data-member-heading-v1]')){
  const m=heading.memberHeadingV1;if(!m)continue;
  heading.textContent=m.team+'：'+(m.role==='parent'?'お子さんの':'自分の')+(tab==='schedule'?'予定・出欠':'記録');
 }""")
replace(" $('member22').hidden=other;"," $('member22').hidden=other||!$('member22').childElementCount;")
replace(" $('development038').hidden=tab!=='records';",""" $('development038').hidden=tab!=='records';
 const dev=$('development038'),ordinaryRoles=new Set(teamNotesMembership052.map(m=>m.role));
 const parentOnly=ordinaryRoles.has('parent')&&!ordinaryRoles.has('athlete')&&!coach;
 const devTitle=dev.querySelector('.record-menu-name-v1'),devHelp=dev.querySelector('.record-menu-help-v1');
 if(devTitle)devTitle.textContent=coach?'自己ベスト・選手育成':parentOnly?'お子さんの自己ベスト・目標':'自己ベスト・目標・体調';
 if(devHelp)devHelp.textContent=coach?'競技記録・目標・コンディション':parentOnly?'お子さんの成長記録・共有された健康情報':'個人記録・目標・コンディション';""")
# Strengthen ordinary-member selection defensively, in addition to existing real RLS.
replace("const saved=teams.get(r.teams.id)||{name:r.teams.name,coach:false};\n   saved.coach ||= r.role==='coach';teams.set(r.teams.id,saved);","const saved=teams.get(r.teams.id)||{name:r.teams.name,coach:false,roles:new Set()};\n   saved.coach ||= r.role==='coach';saved.roles.add(r.role);teams.set(r.teams.id,saved);")
replace("    const shown=athletes.filter(a=>coach||a.status==='active');","""    const teamRole=teams.get(t),linked=new Set([...$('member22').querySelectorAll('[data-parent-athlete]')].flatMap(el=>el.linkedChildren114||[]).filter(c=>c.team===t).map(c=>c.id));
    const shown=athletes.filter(a=>coach||a.status==='active'&&(teamRole.roles.has('athlete')&&a.user_id===uid||teamRole.roles.has('parent')&&linked.has(a.id)||!teamRole.roles.has('athlete')&&!teamRole.roles.has('parent')&&(showStaff||staffPanelAllowed040)));
""".rstrip())
replace(" for(const [i,label] of ['自己ベスト','育成・大会','怪我・体調'].entries()){"," for(const [i,label] of ['自己ベスト',teamNotesMembership052.some(m=>m.role==='coach')?'育成・大会':'目標・大会','怪我・体調'].entries()){")
replace("for(const [key,id] of Object.entries(ids)){$(id).className=key===tab?'primary':'soft';$(id).setAttribute('aria-pressed',String(key===tab));}","for(const [key,id] of Object.entries(ids)){$(id).className=key===tab?'primary':'soft';$(id).setAttribute('aria-pressed',String(key===tab));const icon=$(id).querySelector('span');if(icon&&icon.id!=='chatUnreadBadgeV1')icon.setAttribute('aria-hidden','true');}")
replace('β版 0.52（更新130）','β版 0.52（更新131）')
index.write_text(s);w=sw.read_text();assert w.count('ui130')==1;sw.write_text(w.replace('ui130','ui131'));print('candidate',digest(index),digest(sw))
