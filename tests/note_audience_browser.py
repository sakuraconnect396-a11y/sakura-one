"""Actual team notes modules with fictional REST responses. No live DB or account."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright,expect
module=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'team-notes-052.js'
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as browser:
  page=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  page.on('dialog',lambda d:d.accept())
  page.set_content('<meta name="viewport" content="width=device-width, initial-scale=1"><main></main>')
  page.add_script_tag(path=str(module))
  page.evaluate("""()=>{
   window.mode='ready';window.role='coach';window.writes=[];window.calls=[];
   window.rows=[{id:'n1',title:'共通の架空ノート',body:'共通本文',audience:'all',revision:1,updated_at:'2026-12-23T00:00:00Z'},
    {id:'n2',title:'選手だけの架空ノート',body:'選手本文',audience:'athlete',revision:1,updated_at:'2026-12-23T00:00:00Z'},
    {id:'n3',title:'保護者だけの架空ノート',body:'保護者本文',audience:'parent',revision:1,updated_at:'2026-12-23T00:00:00Z'}].map(x=>({...x,pinned:false,team_id:"t",archived:false}));
   const app=createTeamNotes052(document.querySelector('main'),async(path,opts)=>{
     const u=new URL(path,'https://fixture.invalid');calls.push(path);
     if(u.pathname==='/rest/v1/rpc/team_note_audience_ready_v1')return mode==='ready'||mode==='inject';
     if(u.pathname!=='/rest/v1/team_notes_052')return [];
     if(u.searchParams.get('select')==='audience'){
       if(mode==='legacy')throw {code:'42703'};
       if(mode==='network')throw Error('Offline');
       return [];
     }
     if(opts?.method==='POST'||opts?.method==='PATCH'){
       const data=JSON.parse(opts.body);writes.push(data);
       if(opts.method==='POST'){const row={...data,archived:false,id:'created',revision:1,updated_at:'2026-12-23T00:00:00Z'};rows.push(row);return [row]}
       const row=rows.find(r=>'eq.'+r.id===u.searchParams.get('id'));
       Object.assign(row,data,{revision:row.revision+1});return [row];
     }
     if(u.searchParams.has('id'))return rows.filter(r=>'eq.'+r.id===u.searchParams.get('id')&&r.team_id==='t'&&(role==='coach'||(!r.archived&&['all',role].includes(r.audience))));
     if(mode==='legacy')return [rows[0]];
     if(mode==='inject')return [...rows].sort((a,b)=>b.id.localeCompare(a.id));
     const audiences=u.searchParams.get('audience')?.slice(4,-1).split(',');
     return rows.filter(r=>!r.archived&&(role==='coach'||['all',role].includes(r.audience))&&(!audiences||audiences.includes(r.audience))).sort((a,b)=>b.id.localeCompare(a.id));
   });
   window.openRole=(r,m='ready')=>{app.clear(true);role=r;mode=m;app.open([{role:r,teams:{id:'t',name:'架空チーム'}}],()=>true);};
   openRole('coach');
  }""")
  root=page.locator('main')
  expect(root.get_by_text('新しいノートを書く',exact=True)).to_be_visible()
  expect(root.locator('article')).to_have_count(3)
  view=root.get_by_label('表示するノート')
  view.select_option('athlete')
  expect(root.locator('article')).to_have_count(2)
  expect(root.get_by_text('保護者だけの架空ノート',exact=True)).to_have_count(0)
  view.select_option('parent')
  expect(root.locator('article')).to_have_count(2)
  expect(root.get_by_text('選手だけの架空ノート',exact=True)).to_have_count(0)
  view.select_option('any')
  root.get_by_text('新しいノートを書く',exact=True).click()
  form=root.locator('form').filter(has=page.get_by_role('button',name='ノートを掲載',exact=True))
  form.get_by_label('タイトル').fill('新規保護者ノート')
  form.get_by_label('本文').fill('架空の本文')
  form.get_by_role('button',name='ノートを掲載').click()
  assert page.evaluate('writes.length')==0
  form.get_by_label('公開先（必須）').select_option('parent')
  form.get_by_role('button',name='ノートを掲載').click()
  expect(root.get_by_role('heading',name='新規保護者ノート')).to_be_visible()
  assert page.evaluate("writes[0].audience")=='parent'
  page.evaluate("openRole('athlete')")
  expect(root.locator('article')).to_have_count(2)
  expect(root.get_by_role('heading',name='選手だけの架空ノート')).to_be_visible()
  expect(root.get_by_role('heading',name='保護者だけの架空ノート')).to_have_count(0)
  expect(root.get_by_role('heading',name='新規保護者ノート')).to_have_count(0)
  expect(root.get_by_text('新しいノートを書く',exact=True)).to_have_count(0)
  page.evaluate("openRole('parent')")
  expect(root.locator('article')).to_have_count(3)
  expect(root.get_by_role('heading',name='選手だけの架空ノート')).to_have_count(0)
  expect(root.get_by_role('heading',name='新規保護者ノート')).to_be_visible()
  page.evaluate("openRole('athlete','inject')")
  expect(root.get_by_text('ノートの公開先を確認できません。もう一度更新してください。')).to_be_visible()
  expect(root.locator('article')).to_have_count(0)
  page.evaluate("openRole('coach','partial')")
  expect(root.get_by_text('チームノートを取得できません。',exact=False)).to_be_visible()
  expect(root.locator('article')).to_have_count(0)
  expect(root.get_by_text('新しいノートを書く',exact=True)).to_have_count(0)
  page.evaluate("openRole('coach','legacy')")
  expect(root.get_by_text('現在は共通ノートです。',exact=False)).to_be_visible()
  expect(root.locator('article')).to_have_count(1)
  root.get_by_text('新しいノートを書く',exact=True).click()
  expect(root.get_by_label('公開先（必須）')).to_have_count(0)
  print('PASS coach filter + required audience, creator payload, student/guardian separation, fail closed, old shared compatibility',module)
