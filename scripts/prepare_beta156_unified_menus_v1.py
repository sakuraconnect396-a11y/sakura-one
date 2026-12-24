"""Exact beta155 UI-only update; preserve actual feature sections and data."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
expected={'index.html':'f0d275a08abb0f95fa3f74f57268f86f64623790d550df352e1bc3606dc49e9d','team-notes-052.js':'fa33c1e23f7a94c8163770619e5af776ff215c910b6bdadd3313396082af8063','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}
for f,h in expected.items():assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==h,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a))
 s=s.replace(a,b)
start=s.index('function renderRecordQuickV1(tab,coach){');end=s.index('let diaryCommentGeneration133=',start)
s=s[:start]+"""function renderRecordQuickV1(tab,coach){
 // Actual detail sections are now their sole entry, rather than repeated jump buttons.
 $('recordQuickV1').hidden=true;$('recordQuickGroupsV1').replaceChildren();
}
"""+s[end:]
replace("if(devTitle)devTitle.textContent=coach?'自己ベスト・選手育成':parentOnly?'お子さんの自己ベスト・目標':'自己ベスト・目標・体調';","if(devTitle)devTitle.textContent=coach?'選手育成・目標・体調':parentOnly?'お子さんの目標・成長':'目標・育成・体調';")
replace("if(devHelp)devHelp.textContent=coach?'競技記録・目標・コンディション':parentOnly?'お子さんの成長記録・共有された健康情報':'個人記録・目標・コンディション';","if(devHelp)devHelp.textContent=coach?'自己ベスト登録・目標・コンディション':parentOnly?'お子さんの成長記録・共有された健康情報':'自己ベスト登録・目標・コンディション';")
replace("const coachPanel=$('athletes21');coachPanel.hidden=!coach||other;","""const coachPanel=$('athletes21');coachPanel.hidden=!coach||other;
 // One actual record list. Keep team context above the selected team's records.
 if(tab==='records'&&coach){dev.before(coachPanel);$('rankingMenuV1').before($('diary39'),$('competition56'));}
 else if($('teams20').nextElementSibling!==coachPanel)$('teams20').after(coachPanel);""")
replace("noticeJump.hidden=tab!=='contact'||!token||coach||!teamNotes052||!isParentInboxV1();","noticeJump.hidden=true;")
replace("$('contactQuickV1').hidden=tab!=='contact'||!token;","$('contactQuickV1').hidden=true;")
replace("if(tab==='contact'){extra.prepend($('contactQuickV1'),noticeJump,notices,push);$('contactQuickNotesV1').hidden=!noticeJump.hidden;if(!noticeJump.hidden)$('contactQuickV1').lastElementChild.append(noticeJump);notices.open=true;loadNotices48();const session=token;if(session)teamNotes052?.open(teamNotesMembership052,()=>session===token,scopedChatLiveEnabledV1()?'archive':scopedChatRehearsalEnabledV1());}","if(tab==='contact'){extra.prepend(notices,push);notices.open=false;loadNotices48();const session=token;if(session)teamNotes052?.open(teamNotesMembership052,()=>session===token,scopedChatLiveEnabledV1()?'archive':scopedChatRehearsalEnabledV1());}")
replace("if(live)$('teamNotes052').before(panel);else $('tabContent49').append(panel);","if(live)$('tabContent49').prepend(panel);else $('tabContent49').append(panel);")
# Leave same-page quick buttons hidden for existing reset/notification bindings.
# Keep home cross-tab shortcuts, schedule and admin functionality intact.
replace('更新155','更新156')
replace('src="./team-notes-052.js"','src="./team-notes-052.js?v=156"')
style="""<style id="unifiedMenus156">
#recordQuickV1,#contactQuickV1,#parentTeamNoticeJumpV1{display:none!important}
#cloud20 #planner26[data-cloud-tab=records]{padding:0;border:0;box-shadow:none;background:transparent}
#cloud20 #planner26[data-cloud-tab=records]>details{margin:8px 0}
#tabContent49>#scopedChatV1,#tabContent49>#notices48,#tabContent49>#chatPushPanelV1,.contactCard156{background:white;border:1px solid #ecd0dd;border-radius:16px;padding:12px;margin:10px 0;min-width:0;box-sizing:border-box;overflow-wrap:anywhere}
#teamNotes052{padding:0!important;background:transparent!important;box-shadow:none!important;border:0!important}
.contactHead156{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;border-bottom:1px solid #f1e1e8;padding-bottom:8px;margin:0 0 8px}
#cloud20 .contactHead156 h2{color:#84244b;font-size:1.05rem;margin:0;flex:1 1 50%;line-height:1.4}
#cloud20 .contactHead156 button{min-height:44px;width:auto;flex:0 1 auto;margin:0;padding:8px 10px}
.contactCard156>p,.contactCard156>div>p{margin:6px 0;line-height:1.5}
.contactCard156>p:empty,.contactCard156 [data-note-recovery]>p:empty,.contactCard156 [data-note-recovery]>div:empty{display:none}
.contactCard156 .contactStatus156{color:#60535b;background:#fff5f9;border-radius:10px;padding:9px 10px;font-size:.92rem}
.contactCard156 .contactStatus156:empty{display:none}
.contactCard156 .muted{font-size:.88rem}
.contactCard156 details>summary,#teamChat052>summary{background:#f9edf3;border-radius:10px;padding:10px 12px;color:#84244b;font-weight:700;box-sizing:border-box}
#teamChat052{margin:10px 0;background:white;border:1px solid #ecd0dd;border-radius:12px;padding:5px}
#teamNotes052>label{background:white;border:1px solid #ecd0dd;border-radius:12px;padding:8px 12px;display:block}
#teamNotes052>label select{margin-bottom:0}
#cloud20 #notices48>summary,#cloud20 #chatPushPanelV1>summary{font-weight:700;color:#84244b}
#cloud20 #manage45[data-cloud-tab=records] #member22 .family-record-link-v1>summary{min-height:44px;box-sizing:border-box}
</style>"""
replace('</head>',style+'</head>')
p.write_text(s)
p=dist/'team-notes-052.js';s=p.read_text()
replace("const status = el('p'), shown=el('p'), results = el('div');","const status = el('p'), shown=el('p'), results = el('div'),notesArea=el('section'),header=el('div');\n    notesArea.className='contactCard156';header.className='contactHead156';status.className='contactStatus156';")
replace("root.append(label, refresh, status);\n    {\n      select.style.minHeight = refresh.style.minHeight = '44px';\n      status.className = 'muted';\n      root.append(el('p', 'コーチがチームに伝えたいことをまとめています。'));\n    }\n    root.append(shown,results);","root.append(label,notesArea);header.append(heading,refresh);notesArea.append(header,status,shown,results);\n    select.style.minHeight=refresh.style.minHeight='44px';")
replace("pollArea.id = 'teamPolls052';","pollArea.id = 'teamPolls052';pollArea.className='contactCard156';")
replace("let imageReady=null, imageAttempt=0, imagePanels=[], audienceReady = false","let audienceFilterLabel=null;let imageReady=null, imageAttempt=0, imagePanels=[], audienceReady = false")
replace("root.insertBefore(el('p','現在は共通ノートです。選手・保護者別の公開は準備中です。'),results);","notesArea.insertBefore(el('p','現在は共通ノートです。選手・保護者別の公開は準備中です。'),results);")
replace("root.insertBefore(filterLabel,results);","audienceFilterLabel=filterLabel;notesArea.insertBefore(filterLabel,results);")
replace("root.insertBefore(el('p',roles.has('parent')?'保護者向けと共通のノートを表示しています。':'選手向けと共通のノートを表示しています。'),results);","const audienceHint=el('p',roles.has('parent')?'保護者向け・共通':'選手向け・共通');audienceHint.className='muted';notesArea.insertBefore(audienceHint,results);")
replace("root.insertBefore(recovery,shown);","notesArea.insertBefore(recovery,shown);")
replace("root.insertBefore(imageStatus,shown);","notesArea.insertBefore(imageStatus,shown);")
replace("imagePanels=[];imageReady=null;\n        if(audienceReady&&imageService)startImageReadiness();\n        else imageReady=false;","imagePanels=[];imageReady=null;imageAttempt++;imageStatus.hidden=true;imageStatus.textContent='';\n        if(!audienceReady||!imageService)imageReady=false;")
replace("shown.textContent=seenParentNotes.size+'件のお知らせを表示中'+(lookahead?'（続きあり）':'');","shown.textContent=seenParentNotes.size?seenParentNotes.size+'件を表示中'+(lookahead?'（続きあり）':''):'';\n      if(audienceFilterLabel)audienceFilterLabel.hidden=audienceView==='any'&&seenParentNotes.size===0;")
replace("      if (coach && !after) {\n        const create = el('details'), createSummary=el('summary','新しいノートを書く');","      if(!after&&rows.length&&audienceReady&&imageService)startImageReadiness();\n      if (coach && !after) {\n        const create = el('details'), createSummary=el('summary','新しいノートを書く');")
replace("root.append(el('h2',parent?'チームからの投票':'チーム投票'),refresh,status,count,results);","const header=el('div');header.className='contactHead156';header.append(el('h2',parent?'チームからの投票':'チーム投票'),refresh);status.className='contactStatus156';root.append(header,status,count,results);")
replace("count.textContent=seen.size+'件の投票を表示中'+(lookahead?'（続きあり）':'');","count.textContent=seen.size?seen.size+'件の投票を表示中'+(lookahead?'（続きあり）':''):'';")
p.write_text(s)
