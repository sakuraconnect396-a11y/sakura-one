"""Expose already-preserved family attendance drafts when a filter hides them."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='aa1d17937f3f6f343f0e99e631563d6034a259df5802c1fbd1df096e670b1132':
 raise ValueError('Unexpected UX350 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:120],x.count(a)))
 x=x.replace(a,b,1)
one('<style id="diarySheetUx350Style">','''<style id="attendanceDraftUx351Style">
#cloud20 .family-attendance-v1 [data-draft-summary-ux351]{margin:8px 0;padding:8px 10px;border:1px solid #d9ad6b;border-radius:10px;background:#fff5dd;color:#713f0c;overflow-wrap:anywhere}
#cloud20 .family-attendance-v1 [data-draft-summary-ux351] p{margin:0;font-size:.9rem;font-weight:650;line-height:1.45}
#cloud20 .family-attendance-v1 [data-draft-summary-ux351] button{width:100%;min-height:44px;margin:8px 0 0;white-space:normal;overflow-wrap:anywhere;font-size:.9rem}
#cloud20 .family-attendance-v1 [data-draft-row-ux351]{display:block;color:#713f0c;background:#fff5dd;padding:4px 8px;border-radius:6px;font-weight:700;font-size:.85rem;overflow-wrap:anywhere}
#cloud20 .family-attendance-v1 [data-draft-row-ux351][hidden]{display:none}
</style>
<style id="diarySheetUx350Style">''')
one("root.append(scheduleElement037('h4','出欠の回答状況'),answers.group,answerStatus);","""root.append(scheduleElement037('h4','出欠の回答状況'),answers.group,answerStatus);
   const draftSummary351=scheduleElement037('div'),draftText351=scheduleElement037('p'),revealDraft351=scheduleButton037('未送信の入力へ移動',()=>reveal351());
   draftSummary351.dataset.draftSummaryUx351='';draftSummary351.hidden=true;
   draftText351.setAttribute('role','status');revealDraft351.className='soft';revealDraft351.hidden=true;
   draftSummary351.append(draftText351,revealDraft351);root.append(draftSummary351);
   function pendingDrafts351(){return forms.filter(([form])=>attendanceDraft210.has(form.dataset.attendanceEvent199));}
   function syncDraftSummary351(){
    if(!current())return;
    const entries=pendingDrafts351(),hidden=entries.filter(([form])=>form.hidden).length;
    draftSummary351.hidden=!entries.length;revealDraft351.hidden=!hidden;
    const caption='未送信の入力 '+entries.length+'件'+(hidden?'（絞り込みで非表示 '+hidden+'件）':'')+'。まだ保存していません。';
    if(draftText351.textContent!==caption)draftText351.textContent=caption;
    for(const [form] of forms){const mark=form.querySelector('[data-draft-row-ux351]');if(mark)mark.hidden=!attendanceDraft210.has(form.dataset.attendanceEvent199);}
   }
   function reveal351(){
    if(!current()||revealDraft351.hidden)return;
    const entry=pendingDrafts351().find(([form])=>form.hidden);
    if(!entry)return;
    const [form,id,event]=entry;
    if(venueFilter&&venueFilter!==id){venueFilter='';scope.value='';}
    if(answerFilter135!=='all'&&answerFilter135!==form.dataset.savedStatus135)answerFilter135='all';
    const range=familyAttendanceRangeV1(anchor,period);
    if(range){
     if(!familyEventOverlapsV1(event,range[0],range[1])){anchor=event.event_date<today?today:event.event_date;selectedDay='';}
     else if(selectedDay&&!familyEventOverlapsV1(event,selectedDay,familyShiftDayV1(selectedDay,1)))selectedDay='';
    }
    filter();
    if(current()&&!form.hidden&&form.isConnected){form.scrollIntoView({block:'center'});form.querySelector('select[aria-label="出欠"]')?.focus({preventScroll:true});}
   }""")
one("answerStatus.textContent='表示 '+remaining+'件 ／ 対象 '+inRange.length+'件。'+(weeklyOnly?'通常参加は回答不要です。':'未定は欠席とは別です。');","""answerStatus.textContent='表示 '+remaining+'件 ／ 対象 '+inRange.length+'件。'+(weeklyOnly?'通常参加は回答不要です。':'未定は欠席とは別です。');
    syncDraftSummary351();""")
one("if(effective210()===initial210)attendanceDraft210.delete(row.event_id);","""const hadDraft351=attendanceDraft210.has(row.event_id);
     if(effective210()===initial210)attendanceDraft210.delete(row.event_id);""")
one("category:status.value==='absent'?category.value:'',reason:status.value==='absent'?reason.value:''});\n    };","""category:status.value==='absent'?category.value:'',reason:status.value==='absent'?reason.value:''});
     if(hadDraft351!==attendanceDraft210.has(row.event_id))syncDraftSummary351();
    };""")
one("form.append(attendanceScope240(team,athlete.name),title,badge);const practice=eventParts47(event.event_type,event.notes).menu;","""const draftMark351=scheduleElement037('small','未送信の入力あり');draftMark351.dataset.draftRowUx351='';draftMark351.hidden=true;
    form.append(attendanceScope240(team,athlete.name),title,badge,draftMark351);const practice=eventParts47(event.event_type,event.notes).menu;""")
one("attendanceDraft210.delete(row.event_id);\n     const controls=[status,category,reason,save];","""attendanceDraft210.delete(row.event_id);syncDraftSummary351();
     const controls=[status,category,reason,save];""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
