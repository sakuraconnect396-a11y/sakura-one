"""β263 -> β264: optional diary interval times, atomic existing detail format."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='8087922271c377a2da01ea1d1c8fbdde5140b87f6d4317a954a2ad92e1d2dbb4'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:150],h.count(a))
 h=h.replace(a,b)
rep('（更新263）','（更新264）')
rep('function feelingField115(value=\'\'){', '''// The existing session-save RPC accepts detail atomically but no times field.
 // Store an optional readable times section before the existing feeling section.
 // Existing legacy times column is neither rewritten nor discarded.
const diaryTimeDivider264='\\n\\n【練習タイム】\\n';
function splitDiaryTime264(text){
 const at=text.lastIndexOf(diaryTimeDivider264);
 return at<0?[text,'']:[text.slice(0,at),text.slice(at+diaryTimeDivider264.length)];
}
function diaryDisplayTimes264(row){
 const [body]=splitFeeling115(String(row.detail??'')),[,added]=splitDiaryTime264(body);
 return [...new Set([row.times,added].filter(x=>typeof x==='string'&&x.trim()).map(x=>x.trim()))].join('\\n');
}
function appendDiaryTime264(text,value){
 const note=value.trim();
 if(note.includes(feelingDivider115)||note.includes(diaryTimeDivider264))throw Error('タイムはタイム欄に直接記入してください。');
 if(note&&text.includes(diaryTimeDivider264))throw Error('練習内容とタイムを別の欄に記入してください。');
 return note?text+diaryTimeDivider264+note:text;
}
function diaryTimeField264(value='',legacy=''){
 const label=scheduleElement037('label','タイム（任意）'),input=document.createElement('textarea');
 input.rows=2;input.maxLength=4000;input.value=value;input.placeholder='例：3:20、3:18、3:15';
 input.setAttribute('aria-label','タイム');label.append(input);
 if(legacy){const old=scheduleElement037('small','以前のタイム（保持）：'+legacy);old.style.whiteSpace='pre-wrap';label.append(old);}
 return {label,input,combine:body=>appendDiaryTime264(body,input.value)};
}
function showDiaryTimes264(root,value){
 if(!value)return;
 const block=scheduleElement037('div');block.className='diary-times264';block.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;margin:8px 0;';
 block.append(scheduleElement037('strong','タイム'),scheduleElement037('div',value));root.append(block);
}
function feelingField115(value=''){''')
rep('練習内容・種別・場所・感想を合わせて2万文字以内にしてください。','練習内容・タイム・種別・場所・感想を合わせて2万文字以内にしてください。')
rep(""" const content=at<0?body:body.slice(0,at),feeling=at<0?'':body.slice(at+divider.length);""",""" const [content,times]=splitDiaryTime264(at<0?body:body.slice(0,at)),feeling=at<0?'':body.slice(at+divider.length);""")
rep('return {kind,content,feeling,menu:','return {kind,content,feeling,times,menu:')
rep("row.times!=null&&row.times!==''?String(row.times):'—'","diaryDisplayTimes264(row)||'—'")
rep('parsed.kind,parsed.menu,row.times,row.distance_km','parsed.kind,parsed.menu,diaryDisplayTimes264(row),row.distance_km')
rep("  add('タイム',row.times);add('実走距離'","  add('タイム',diaryDisplayTimes264(row));add('実走距離'")
rep(" if(row.calendarDetailsUnavailableV1)item.append", " if(!row.calendarDetailsV1)showDiaryTimes264(item,diaryDisplayTimes264(row));\n if(row.calendarDetailsUnavailableV1)item.append")
rep("const [training115,note115]=splitFeeling115(row.detail);const parsed98=readDiary98(training115);","const [training115,note115]=splitFeeling115(row.detail),[training264,times264]=splitDiaryTime264(training115);const parsed98=readDiary98(training264);")
rep("item.append(detail);showFeeling115(item,note115);","item.append(detail);showDiaryTimes264(item,diaryDisplayTimes264(row));showFeeling115(item,note115);")
rep('const feeling=feelingField115(note115);detail.setAttribute','const feeling=feelingField115(note115),timing264=diaryTimeField264(times264,row.times||\'\');detail.setAttribute')
rep('training=readDiary98(parts[0]);','training=readDiary98(splitDiaryTime264(parts[0])[0]);')
rep('                showFeeling115(actual231,parts[1]);','                showDiaryTimes264(actual231,diaryDisplayTimes264(recorded));showFeeling115(actual231,parts[1]);')
# History editor and new form use same field.
assert h.count('category98.wrap,detail,feeling.label,distance.root')==2
h=h.replace('category98.wrap,detail,feeling.label,distance.root','category98.wrap,detail,timing264.label,feeling.label,distance.root')
rep('p_detail:feeling.combine(encoded230),','p_detail:feeling.combine(timing264.combine(encoded230)),')
rep("        if(row.times!=null&&row.times!=='')item.append(scheduleElement037('p','タイム：'+row.times));\n","")
rep('const feeling=feelingField115();const category98=',"const feeling=feelingField115(),timing264=diaryTimeField264();const category98=")
rep("dirty||detail.value||feeling.input.value","dirty||detail.value||timing264.input.value||feeling.input.value")
rep("detail.value='';feeling.input.value='';for(const input of fields","detail.value='';timing264.input.value='';feeling.input.value='';for(const input of fields")
rep('p_detail:feeling.combine(encoded),','p_detail:feeling.combine(timing264.combine(encoded)),')
rep("!dirty&&!detail.value.trim()&&!feeling.input.value.trim()","!dirty&&!detail.value.trim()&&!timing264.input.value.trim()&&!feeling.input.value.trim()")
# Coach correction keeps both storage formats without transferring old values or
# exposing duplicate timing text in the main editor. Existing CAS uses raw original.
rep("  const detail=field('練習内容','textarea',row.detail);detail.required=true;detail.maxLength=20000;\n  const times=field('タイム','textarea',row.times);times.maxLength=20000;", """  const [oldTraining264,oldFeeling264]=splitFeeling115(row.detail),[coachBody264,coachTime264]=splitDiaryTime264(oldTraining264);
  const hasAdded264=oldTraining264.includes(diaryTimeDivider264);
  const detail=field('練習内容','textarea',hasAdded264?coachBody264+(oldFeeling264?feelingDivider115+oldFeeling264:''):row.detail);detail.required=true;detail.maxLength=20000;
  const times=field('タイム','textarea',hasAdded264?coachTime264:row.times);times.maxLength=hasAdded264?4000:20000;
  const legacyTimes264=hasAdded264&&row.times?field('以前のタイム','textarea',row.times):null;if(legacyTimes264)legacyTimes264.maxLength=20000;""")
rep("   attempt={p_team:team,p_athlete:athlete.id,p_log:row.id,p_expected:{detail:row.detail,times:row.times??null,distance_km:row.distance_km??null},p_detail:detail.value,p_times:times.value||null,p_distance:km,p_reason:reason.value};", """   let body264=detail.value;
   try{if(hasAdded264){const [main264,note264]=splitFeeling115(body264);body264=appendDiaryTime264(main264,times.value)+(note264?feelingDivider115+note264:'');}}catch(e){feedback.textContent=e.message;return;}
   if([...body264].length>20000){feedback.textContent='練習内容・タイム・感想を合わせて2万文字以内にしてください。';return;}
   attempt={p_team:team,p_athlete:athlete.id,p_log:row.id,p_expected:{detail:row.detail,times:row.times??null,distance_km:row.distance_km??null},p_detail:body264,p_times:(hasAdded264?(legacyTimes264?.value??row.times):times.value)||null,p_distance:km,p_reason:reason.value};""")
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
