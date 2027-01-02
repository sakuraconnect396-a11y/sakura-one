"""Exact artifact and synthetic roles: critical planner visibility status text."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta151_planner_filters_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

def measure(loc,scale,label):
    expect(loc).to_be_visible()
    d=loc.evaluate("""e=>{let b=e.getBoundingClientRect(),r=document.createRange();r.selectNodeContents(e);
      return {font:parseFloat(getComputedStyle(e).fontSize),root:parseFloat(getComputedStyle(document.documentElement).fontSize),
      height:b.height,width:b.width,color:getComputedStyle(e).color,
      rects:[...r.getClientRects()].filter(z=>z.width>0).map(z=>[z.left-b.left,b.right-z.right,z.top-b.top,b.bottom-z.bottom]),
      cell:e.closest('button')?.getBoundingClientRect().height||null};}""")
    print(label,scale,d,flush=True)
    if BASE:assert d['font']<.7*d['root'],d
    else:
        factor=.7 if label=='day draft' else .8
        assert d['font']>=factor*d['root']-.2,d
        assert all(min(rect)>=-1.5 for rect in d['rects']),d
    return d

def run(b,role,w,scale):
    p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
    a=API(role);cal=fixture(p,a,ROOT,True)
    button=cal.get_by_role('button',name='一括編集',exact=True)
    draft=cal.locator('.schedule-grid037 [data-log-date="2026-12-12"] .draftMark120')
    if role!='coach':
        expect(button).to_have_count(0);expect(draft).to_have_count(0)
        expect(p.locator('.draftMark120')).to_have_count(0)
        assert not a.planner_reads and not a.planner_writes
    else:
        expect(draft).to_have_text('下書き');measure(draft,scale,'day draft')
        expect(cal.locator('.schedule-grid037 [data-log-date="2026-12-13"] .draftMark120')).to_have_text('下書き')
        expect(cal.locator('.schedule-grid037 [data-log-date="2026-12-14"] .draftMark120')).to_have_count(0)
        button.click();panel=cal.locator('.panel120');rows=panel.locator('.pick120:visible');expect(rows).to_have_count(4)
        private=panel.locator('.private120').first; live=panel.locator('.live120').first
        expect(private).to_have_text('未公開');expect(live).to_have_text('公開済み')
        measure(private,scale,'list draft');measure(live,scale,'list published')
        state=panel.get_by_label('表示する公開状態');state.select_option('draft');expect(rows).to_have_count(2)
        expect(panel.locator('.live120:visible')).to_have_count(0)
        state.select_option('published');expect(rows).to_have_count(2)
        expect(panel.locator('.private120:visible')).to_have_count(0)
        state.select_option('all');expect(rows).to_have_count(4)
        assert not a.planner_writes
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    p.locator('#logout20').click();expect(p.locator('.draftMark120')).to_have_count(0);p.close()
    print('PASS',role,w,scale,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,scale)
