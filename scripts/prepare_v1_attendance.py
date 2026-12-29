"""Apply the review-only attendance overlay to the pinned local beta265–314 invite fixture."""
from pathlib import Path
from hashlib import sha256

def apply(page):
    raw=page.read_bytes()
    digest=sha256(raw).hexdigest()
    paginated=digest=="5e11f05f28e18c9c9ab857b056e3c29641ccfe727a1dd342bce4d504f2e14bc5"
    modern=paginated or digest in {
        '786c5153bd1ae56a92962d0c7e9c4d3150c363370010a52def21ad748621ad6f',  # 299
        'cc99c09db1387d2cf38092c8df3afe9d2d14ad91725a090482c37ec6e5c036ba',  # 290
        'd9e58eba23f43953706aa1d713085655f383f32cf87a88851db0c52b3f68b7bc',  # 289
    }
    linked=modern or digest=='0182caf88f22cd1dcf762f1267a39bac434f82429d1cc730937b3faaf4107f01' or digest=='873868080b37ae826f1b4332e997a878ae3b892709381c2724119cc0bb18f7e4'
    joint=linked or digest=='97d1c7aa54f5b08ad2f44b5148220251dddcd89f43fc4c939b56ccc6a62613bc'
    if not joint and digest!='29d71f63e113b7898c809bfbd52c3d294c1e3b97f99a903ecab0d61fb87d3319':
        raise ValueError('Review beta and invitation changes first')
    html=raw.decode()
    def rep(old,new,n=1):
        nonlocal html
        if html.count(old)!=n:
            raise ValueError(old)
        html=html.replace(old,new)
    def before(anchor,s):
        rep(anchor,s+'\n'+anchor)

    before('async function practiceScope111(',Path(__file__).with_name('attendance_policy_v1.js').read_text())
    # Family list and calendar share the projection. Keep the original timestamp for CAS.
    rep('personal.allowed(a.team_events,a.event_id));','personal.allowed(a.team_events,a.event_id)).map(r=>plannedAnswerV1(r,scheduledFamilyV1(team,r,personal)));')
    rep('profile.allowed(r.team_events,r.event_id)));','profile.allowed(r.team_events,r.event_id))).map(r=>plannedAnswerV1(r,scheduledFamilyV1(team,r,profile)));')
    before("    for(const [v,l] of [['attending','参加']", """    const automatic=scheduledFamilyV1(team,row,personal);
    if(automatic)form.dataset.weeklyPlan='true';""")
    rep('status.add(new Option(l,v));',"if(!automatic||v!=='undecided')status.add(new Option(l,v));")
    rep('form.append(status,category,reason,save,msg,reload);',"""if(automatic)form.append(scheduleElement037('small','通常参加は回答不要です。欠席・振替時のみ変更してください。'));
    form.append(status,category,reason,save,msg,reload);""")
    rep("const sync=()=>{category.required=status.value", "const sync=()=>{save.hidden=automatic&&status.value==='attending'&&savedStatus==='attending';category.required=status.value")
    before("     if(typeof savedAt!=='string'", "     if(automatic&&status.value==='attending'&&savedStatus==='attending')return;")
    rep('initial199=draft199();initial210=effective210();showBadge199(savedStatus);','initial199=draft199();initial210=effective210();sync();showBadge199(savedStatus);')
    before('    answers.paint(answerFilter135,options,',"""    const weeklyOnly=inRange.length>0&&inRange.every(([f])=>f.dataset.weeklyPlan);
    if(weeklyOnly){options.splice(3,1);if(answerFilter135==='undecided')answerFilter135='all';}""")
    rep("+'件。未定は欠席とは別です。保存された回答を表示しています。';","+'件。'+(weeklyOnly?'通常参加は回答不要です。':'未定は欠席とは別です。');")
    rep('const regularDay256=date=>ready&&week','const regularDay256=date=>weeklyModeV1(team)&&ready&&week')
    rep("if(value==='確認が必要'&&!count", "if(value==='未定'&&!count)continue;if(value==='確認が必要'&&!count")
    rep("n||k!=='確認が必要'","n||!['未定','確認が必要'].includes(k)")
    # Refresh existing mounted attendance panels only after a confirmed decision, including lost ACK readback.
    before(' return loadAttendance();\n}',""" box.refreshPlanV1=()=>{if(baseCurrent()&&box.isConnected)void loadAttendance()};
 box.dataset.planTeamV1=team;""")
    before('async function renderCoachAttendance136(', """function refreshApprovedV1(team,decision){
 if(decision!=='approved')return;
 for(const box of document.querySelectorAll('[data-plan-team-v1]'))if(box.dataset.planTeamV1===team)box.refreshPlanV1?.();
}""")
    for name in ['attempt','sent']:
        rep(name+'.refreshed=true;void loadEvents46(true);',name+'.refreshed=true;refreshApprovedV1(team,'+name+'.observed);void loadEvents46(true);')
    rep("const excluded=new Set(exceptions.map(parts=>parts.join('|')));","const excluded=exclusionsV1(exceptions),seenPlans=new Set();")
    before('  const e=row.team_events;\n  for(let d=e.event_date',"""  const key=JSON.stringify([row.event_id,row.athlete_id]);
  if(!row.event_id||!row.athlete_id||seenPlans.has(key))throw Error('参加対象が重複しています。');
  seenPlans.add(key);""")
    rep('groups.get(row.event_id).push({...row,offDay:', 'groups.get(row.event_id).push({...plannedAnswerV1(row,regularPracticeV1(team,e)),offDay:')
    rep("if(group[0].weekly&&status!=='absent')continue;", "if(group[0].weekly&&status!=='absent'||status==='undecided'&&regularPracticeV1(team,event))continue;")
    before('  if(!countsReady){parent.append',"""  if(!weeklyModeV1(team)){parent.append(scheduleElement037('small','参加対象を登録して回答を確認してください。'));return;}""")
    # Coach event detail uses the same authorized exclusions as the home view.
    rep("const rows=await scheduleRows037('event_attendance',{team_id:'eq.'+team,event_id:'eq.'+event.id,select:'athlete_id,status,reason,athletes(name,status)',order:'athlete_id'},visible);",
        """const registered=await scheduleRows037('event_attendance',{team_id:'eq.'+team,event_id:'eq.'+event.id,select:'athlete_id,status,reason,athletes(name,status)',order:'athlete_id'},visible);
     if(!visible())return;
     const regular=regularPracticeV1(team,event);
     const exclusions=regular?exclusionsV1(await request('/rest/v1/rpc/coach_practice_exclusions_118',{method:'POST',body:JSON.stringify({t:team,first_day:event.event_date})})):null;
     const rows=rosterPlanV1(team,event,registered,exclusions);""")
    rep("+'名 ／ 未定 '+active.filter(x=>x.status==='undecided').length+'名'", "+'名'+(regular?'':' ／ 未定 '+active.filter(x=>x.status==='undecided').length+'名')")
    before('      const unknown=active.filter',"""      if(regular)opts.pop();""")
    rep("!['attending','absent','undecided'].includes(row.status)","!['attending','absent','undecided','off'].includes(row.status)")
    rep("!['attending','absent','undecided'].includes(r.status)).length","!['attending','absent','undecided','off'].includes(r.status)).length")
    rep("+'名。未定と欠席は別です。現在在籍の登録済み選手だけを集計しています。'", "+'名。'+(regular?'曜日対象外は参加予定に含めません。':'未定と欠席は別です。現在在籍の登録済み選手だけを集計しています。')")
    rep("在籍外）')+' ／ '+(attendanceStatusV1[row.status]||'未確認')+(row.reason","在籍外）')+' ／ '+(row.status==='off'?'曜日対象外':attendanceStatusV1[row.status]||'未確認')+(row.reason")
    # Selected coach calendar: only a registered, non-excluded practice may be inferred.
    rep("status:'eq.attending',select:'team_id,event_id,athlete_id,status'", "status:weeklyModeV1(team)?'in.(attending,undecided)':'eq.attending',select:'team_id,event_id,athlete_id,status'")
    before('    const present=new Set(attendance.flat()',"""    const regularIds=new Set(candidates.filter(e=>regularPracticeV1(team,{...e,event_type:e.kind,event_date:e.start_date})).map(e=>e.id));""")
    rep("r.status==='attending'&&ids.includes(r.event_id)", "(r.status==='attending'||r.status==='undecided'&&regularIds.has(r.event_id))&&ids.includes(r.event_id)")
    before('function renderSchedule037(view,',Path(__file__).with_name('schedule_targets_v1.js').read_text())
    before('  const roster186=coach&&!row', '  let targets;')
    rep("if(roster186)roster186.box.hidden=kind.select.value!=='competition';","if(roster186)roster186.box.hidden=kind.select.value!=='competition';targets?.sync();")
    before('  if(quick&&coach){\n   source.select.value',"""  if(roster186)targets=scheduleTargetsV1({team,form,venue,note:venueNote,roster:roster186,save,feedback,valid:()=>current()&&form.isConnected,syncKind,kind,locations,athletes});""")
    before('   if(common&&competition&&eventRosterPending186.has(team))',"""   if(common&&targets?.enabled()){
    return targets.submit(e,data,menu.value,notes.value,type85.select.value,async total=>{
     const [y,m]=start.value.split('-').map(Number);month=new Date(y,m-1,1);day=start.value;annual=false;
     editor.replaceChildren();loadedYear=null;filter.select.value='all';await refresh();
     if(current()&&loadedYear!==null)message.textContent=total+'人の個人予定に保存しました。';
    });
   }""")
    if joint:
        rep('valid,syncKind,locations,athletes}) {','valid,syncKind,kind,locations,athletes}) {')
        before(' return {sync,submit,enabled:()=>toggle.checked};',Path(__file__).with_name('joint_targets_268.js').read_text())
        rep('people=rows;draw();ready=true;', '''people=rows;draw();ready=true;
   if(wasJoint&&autoOpened&&previousSite){
    const site=Array.from(body.querySelectorAll('fieldset:first-of-type input')).find(i=>i.value===previousSite);
    if(site){site.checked=true;site.onchange()}
   }''')
        rep("el('summary','繰り返しを設定')","el('summary','今回のみ・毎週固定など')")
        rep("['','繰り返さない'],['weekly','毎週']","['','今回のみ'],['weekly','毎週固定']")
        before('  if(!confirm(data.title+',"""  const dates=targetDates(data);
  if(!dates.length)return;
  if(dates.length*selected.length>1000){feedback.textContent='期間または人数を分けてください。';return}
  const period=dates.length===1?'':('毎週固定・全'+dates.length+'回（祝日・休業日を含む）'+dates[0]+'〜'+dates.at(-1)+' ／ ');""")
        rep('if(!confirm(data.title+', 'if(!confirm(period+data.title+')
        rep('const payload=selected.map(a=>({team_id:team','const payload=dates.flatMap(date=>selected.map(a=>({team_id:team')
        rep('start_date:data.event_date,end_date:data.end_date,start_time:data.start_time','start_date:date,end_date:fixed.checked?date:data.end_date,start_time:data.start_time')
        rep('goal:data.calendar_goal}));','goal:data.calendar_goal})));')
        rep('athlete_schedule_entries?select=id,team_id,athlete_id','athlete_schedule_entries?select=id,team_id,athlete_id,start_date')
        rep('if(!Array.isArray(result)||result.length!==selected.length||new Set(result.map(r=>r.athlete_id)).size!==selected.length||',"""const expected=new Set(payload.map(r=>JSON.stringify([r.athlete_id,r.start_date])));
   if(!Array.isArray(result)||result.length!==payload.length||new Set(result.map(r=>r.id)).size!==payload.length||
      result.some(r=>!expected.delete(JSON.stringify([r.athlete_id,r.start_date])))||""")
    if linked:
        before('   const payload=dates.flatMap(',Path(__file__).with_name('joint_save_269.js').read_text())
        rep("el('small','拠点・区分の変更で対象を再選択します。選手別", "el('small',wasJoint?'選択した選手だけを日付別の出欠名簿に登録します。':'拠点・区分の変更で対象を再選択します。選手別")
        rep('if(!confirm(period+data.title+',"""if(wasJoint&&data.end_date!==data.event_date){feedback.textContent='合同練習は1日単位です。毎週固定は固定する最終日を選んでください。';return}
  if(!confirm(wasJoint?period+data.title+' ／ '+selected.length+'人を参加予定にします。\\n'+selected.map(a=>a.name).join('、'):period+data.title+""")
        rep('type85.select.value,async total=>','type85.select.value,async (total,sessions)=>')
        rep("message.textContent=total+'人の個人予定", "message.textContent=sessions?'合同練習 '+sessions+'回・各'+total+'人を参加予定にしました。':total+'人の個人予定")
        rep("feedback.textContent=sent?'保存結果", "feedback.textContent=wasJoint&&['PGRST202','42501','23505','22023'].includes(error?.code)?({PGRST202:'合同練習の出欠連携は未接続です。',42501:'所属と権限を再確認してください。',23505:'重複する日があります。全日程の登録を中止しました。',22023:'対象と日付を確認してください。'})[error.code]:sent?'保存結果")
        rep('}catch{\n   if(!valid())return;\n   feedback.textContent=wasJoint','}catch(error){\n   if(!valid())return;\n   feedback.textContent=wasJoint')
        if modern:
            before('async function practiceScope111(',Path(__file__).with_name('joint_scope_289.js').read_text())
            before('   rows=common.sort((a,b)=>Number(a.cancelled)',"   await readJoint289(common.filter(e=>e.event_type==='practice'),()=>current()&&g===generation,team);if(!current()||g!==generation)return;")
            before("   const parts=eventParts47(r.menu?'menu':r.kind,r.notes);"+chr(10)+"   if(!parentView||weekly.participating",Path(__file__).with_name('joint_editor_289.js').read_text())
            rep("if(!r.menu)card.append(scheduleButton037('一括編集", "if(!r.menu&&!r.joint_ids_v1)card.append(scheduleButton037('一括編集")
            before(' const days=[];'+chr(10)+' for(const e of events){',' await readJoint289(events,current,team);')
            if paginated:
                # Validate all pages and composite attendance keys before loading roster scopes.
                rep("const rows=(await scheduleRows037('event_attendance',{", "const rows=(await jointAnswers289(await scheduleRows037('event_attendance',{")
                rep("},current)).filter(a=>a.team_events.event_type", "},current),current,team)).filter(a=>a.team_events.event_type")
            else:
                rep("const rows=(await request('/rest/v1/event_attendance?'+new URLSearchParams({","const rows=(await jointAnswers289(await request('/rest/v1/event_attendance?'+new URLSearchParams({")
                rep("}))).filter(a=>a.team_events.event_type", "})),current,team)).filter(a=>a.team_events.event_type")
            before('   profile=policy;week=profile?.plan||null;', '   await jointAnswers289(attendance,valid,team);if(!valid())return;')
        else:
            before('   rows=common.sort((a,b)=>Number(a.cancelled)',"""   // Never require a new schema for an ordinary calendar.
   const joint=common.filter(e=>e.event_type==='practice'&&!e.calendar_location_id&&isJoint107(e.title));
   for(let i=0;i<joint.length;i+=50){
    const batch=joint.slice(i,i+50),ids=batch.map(e=>e.id);
    if(ids.some(id=>!/^[-a-zA-Z0-9_]+$/.test(id)))throw Error();
    const scopes=await scheduleRows037('team_events',{team_id,id:'in.('+ids.join(',')+')',select:'team_id,id,joint_ids_v1',order:'id'},()=>current()&&g===generation);
    if(!current()||g!==generation)return;
    if(scopes.length!==ids.length||new Set(scopes.map(s=>s.id)).size!==ids.length)throw Error();
    for(const e of batch){
     const item=scopes.find(s=>s.team_id===team&&s.id===e.id);
     if(!item||!Array.isArray(item.joint_ids_v1)||!item.joint_ids_v1.length)throw Error();
     e.joint_ids_v1=item.joint_ids_v1;
    }
   }""")
        rep('const key=JSON.stringify([e.event_type,e.calendar_closure','const key=JSON.stringify([e.joint_ids_v1?e.id:null,e.event_type,e.calendar_closure')
        rep('  const eligible=parentView?rows.filter(r=>{',"""  const scoped=rows.filter(r=>r.joint_ids_v1==null||Array.isArray(r.joint_ids_v1)&&(coach&&!athlete||r.joint_ids_v1.includes(athlete)));
  const eligible=parentView?scoped.filter(r=>{""")
        rep('}):coach?rows.filter(r=>coachPracticeVisible254(r)&&coachMeetVisible260(r)):rows.filter(', '}):coach?scoped.filter(r=>coachPracticeVisible254(r)&&coachMeetVisible260(r)):scoped.filter(')
        rep("function allowed(e,key=e.id){","""function allowed(e,key=e.id){
  if(e.joint_ids_v1!=null)return Array.isArray(e.joint_ids_v1)&&e.joint_ids_v1.includes(id);
  if(!e.calendar_location_id&&isJoint107(e.title)&&key)return true;""")
        rep("offDay:e.event_type==='practice'&&excluded.has", "offDay:e.event_type==='practice'&&!isJoint107(e.title)&&excluded.has")
        rep("if(['practice','makeup'].includes(e.event_type)&&e.event_date>=", "if(!(isJoint107(e.title)&&!e.calendar_location_id)&&['practice','makeup'].includes(e.event_type)&&e.event_date>=")
        rep("if(!r.common||r.menu||r.kind!=='practice'||r.cancelled||!r.attendance_required||r.start_date!==date", "if(r.joint_ids_v1!=null||!r.common||r.menu||r.kind!=='practice'||r.cancelled||!r.attendance_required||r.start_date!==date")
    if modern:
        anchor="  }else if(!card.querySelector('.break100'))card.hidden=true;"
        rep(anchor,anchor+chr(10)+Path(__file__).with_name('joint_parent_289.js').read_text())
        rep("if(!r.menu&&!r.readOnly&&!r.cancelled&&(coach?", "if(!r.joint_ids_v1&&!r.menu&&!r.readOnly&&!r.cancelled&&(coach?")

        rep('if(!e.calendar_location_id&&isJoint107(e.title)&&key)return true;', 'if(!e.calendar_location_id&&isJoint107(e.title)&&key)return false;')
        rep('coach&&!athlete||r.joint_ids_v1.includes(athlete)','coach&&!athlete&&r.joint_ids_v1.length||r.joint_ids_v1.includes(athlete)')
    if paginated:
        # Do not change historical pinned candidates.
        begin=html.index('function scheduleTargetsV1(')
        end=html.index(' // Joint practice opens the picker',begin)
        body=html[begin:end]
        if body.count('let sent=false;')!=1 or body.count('await done(')!=2:
            raise ValueError('Review target save lifecycle')
        guard=Path(__file__).with_name('target_write_314.js').read_text()
        body=body.replace('  let sent=false;',guard+'  let sent=false;')
        body=body.replace('if(JSON.stringify(people)!==JSON.stringify(fresh))throw Error();',
                          'if(JSON.stringify(people)!==JSON.stringify(fresh))throw Error();'+chr(10)+'   if(!begin314())return;')
        body=body.replace('await done(', 'finish314(true);await done(')
        body=body.replace('}catch(error){', """}catch(error){
   if(sent&&(directScheduleRejected311(error)||['PGRST202','22023'].includes(error?.code))){
    finish314(true);sent=false;
   }""")
        body=body.replace('}finally{form.inert=false;saving=false;', '}finally{finish314(false);form.inert=false;saving=false;')
        html=html[:begin]+body+html[end:]
        before("  const close=()=>{if(live())onClose();};", """  if(tx.batch314){
   root.append(el('p',tx.days+'回・各'+tx.count+'人。対象者ごとの予定を確認してから次の登録に進んでください。'),
    btn('入力を閉じて予定を再取得',()=>{
     if(valid()&&confirm('保存結果は未確認です。再送せずに入力を閉じて予定を再取得しますか？'))onClose();
    }));
   return;
  }""")
    page.write_text(html)
