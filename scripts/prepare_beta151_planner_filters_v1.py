"""Exact beta150: select visible planned rows safely, preserve existing writes."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='e4d2c53b6fb1550adad02b92c3f1258ab32bde038513320c7590166e9d8e84fa'
s=p.read_text();a=s.index(' async function manage(onlyDraft,chosen=null){');b=s.index('\n function attach(form,saveButton,feedback){',a);block=s[a:b]
def rep(old,new):
 global block
 assert block.count(old)==1,(old[:100],block.count(old))
 block=block.replace(old,new)
rep("""   const selected=new Set(),checks=[],all=tick(root,date.slice(0,7)+' すべて選択（'+list.length+'件）');
   const info=el('strong');root.append(info);
   const update=()=>{all.indeterminate=selected.size>0&&selected.size<list.length;info.textContent=selected.size+'件を選択';all.checked=!!list.length&&selected.size===list.length;};""","""   const selected=new Set(),checks=[],controls=el('div'),listRoot=el('div');controls.className='planner-filter151';
   const headline=el('p',date.slice(0,7)+' ／ 未公開 '+list.filter(draft).length+'件 ／ 公開済み '+list.filter(r=>!draft(r)).length+'件');
   root.append(headline,controls);
   const state=select(controls,'表示する公開状態',[['all','すべて'],['draft','未公開のみ'],['published','公開済みのみ']]);
   state.parentElement.hidden=onlyDraft;
   const kind=select(controls,'予定の種類で絞り込み',[['all','すべて'],...Object.entries(labels)]);
   const sourceSites=[...new Set(list.map(r=>r.payload.calendar_location_id||''))];
   const source=select(controls,'表示する拠点',[['all','すべて'],...sourceSites.map(id=>[id,siteName(id)])]);
   const search=field(controls,'予定名・場所で検索','search');search.maxLength=100;
   const count=el('p'),all=tick(controls,'表示中の予定をすべて選択'),info=el('strong'),warn=el('p');
   count.setAttribute('role','status');warn.setAttribute('role','status');warn.className='selection-warning151';
   const clearSelection=btn('選択をすべて解除',()=>{selected.clear();for(const {check} of checks)check.checked=false;update();});
   const resetFilters=btn('絞り込みを解除',()=>{state.value='all';kind.value='all';source.value='all';search.value='';update();});
   controls.append(count,info,warn,clearSelection,resetFilters);root.append(listRoot);
   let visible=[],apply=null;
   const norm=v=>String(v??'').normalize('NFKC').toLocaleLowerCase('ja').replace(/\\s+/g,'');
   const matches=r=>{
    const p=r.payload,q=norm(search.value);
    return (state.value==='all'||(state.value==='draft')===draft(r))&&
     (kind.value==='all'||kind.value===category(payload(r)))&&
     (source.value==='all'||source.value===(p.calendar_location_id||''))&&
     (!q||norm([p.title,p.event_date,p.location,siteName(p.calendar_location_id),p.detail].filter(Boolean).join(' ')).includes(q));
   };
   const update=()=>{
    visible=checks.filter(({r,b})=>{const show=matches(r);b.hidden=!show;return show;});
    const visibleSelected=visible.filter(({r})=>selected.has(r)).length,hiddenSelected=selected.size-visibleSelected;
    count.textContent=visible.length+'件を表示 ／ 全'+list.length+'件';
    all.checked=!!visible.length&&visibleSelected===visible.length;all.indeterminate=visibleSelected>0&&visibleSelected<visible.length;
    all.disabled=!visible.length;clearSelection.disabled=!selected.size;
    info.textContent=selected.size+'件を選択'+(hiddenSelected?'（表示外 '+hiddenSelected+'件）':'');
    warn.textContent=hiddenSelected?'選択した予定に表示外のものがあります。絞り込みを解除するか、選択を解除してください。':!visible.length&&list.length?'条件に合う予定はありません。':'';
    if(apply)apply.disabled=busy||!selected.size||!!hiddenSelected;
   };""")
rep("    root.append(b);checks.push(check);","    listRoot.append(b);checks.push({r,b,check});")
rep("   all.onchange=()=>{const yes=all.checked;for(const c of checks){c.checked=yes;c.onchange();}};\n   update();", "   all.onchange=()=>{const yes=all.checked;for(const {r,check} of visible){check.checked=yes;if(yes)selected.add(r);else selected.delete(r);}update();};\n   state.onchange=kind.onchange=source.onchange=search.oninput=update;\n   update();")
rep("   const apply=btn('選択した予定に反映',async()=>{", "   apply=btn('選択した予定に反映',async()=>{")
rep("     if(!selected.size)fail('予定を選択してください。');", "     if(!selected.size)fail('予定を選択してください。');\n     if([...selected].some(r=>!matches(r)))fail('表示外の選択を確認してください。');")
rep("    }catch(e){note(feedback,message(e));}finally{apply.disabled=false;root.inert=false;}", "    }catch(e){note(feedback,message(e));}finally{root.inert=false;update();}")
rep("   apply.className='primary';root.append(apply,feedback);", "   apply.className='primary';root.append(apply,feedback);update();")
s=s[:a]+block+s[b:];assert s.count('更新150）')==1;s=s.replace('更新150）','更新151）')
css='''#cloud20 .planner-filter151{display:grid;grid-template-columns:minmax(0,1fr);gap:7px;background:#fff4f8;border:1px solid #e1c9d5;border-radius:12px;padding:10px;margin-bottom:8px}
#cloud20 .planner-filter151 select,#cloud20 .planner-filter151 input[type="search"]{width:100%;max-width:100%;min-height:44px}
#cloud20 .planner-filter151 p{margin:2px 0;overflow-wrap:anywhere}
#cloud20 .selection-warning151{color:#9b3842;font-weight:600}
#cloud20 .planner-filter151 .tick120{min-height:44px}
#cloud20 .panel120 .pick120[hidden],#cloud20 .planner-filter151 [hidden]{display:none!important}
'''
s=s.replace('</style>',css+'</style>',1);p.write_text(s);print('index',hashlib.sha256(p.read_bytes()).hexdigest())
