"""Synthetic roles: planner action labels scale without hiding actions or clipping text."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta151_planner_filters_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

def bounds(loc,scale,label):
    vals=loc.evaluate_all("""es=>es.map(e=>{const b=e.getBoundingClientRect(),r=document.createRange();r.selectNodeContents(e);
      return {name:e.textContent,font:parseFloat(getComputedStyle(e).fontSize),root:parseFloat(getComputedStyle(document.documentElement).fontSize),
      x:b.x,y:b.y,w:b.width,h:b.height,rects:[...r.getClientRects()].filter(z=>z.width>0).map(z=>[z.left-b.left,b.right-z.right,z.top-b.top,b.bottom-z.bottom])};})""")
    print(label,scale,vals,flush=True)
    for v in vals:
        assert v['h']>=44 and v['w']>=44,v
        if BASE:
            assert v['font']==(14 if label=='primary' else 13),v
        else:
            factor=.875 if label=='primary' else .8125
            assert v['font']>=v['root']*factor-.2,v
        assert all(min(r)>=-1.5 for r in v['rects']),v
    for i,v in enumerate(vals):
        for z in vals[:i]:
            assert v['x']>=z['x']+z['w']-.5 or z['x']>=v['x']+v['w']-.5 or v['y']>=z['y']+z['h']-.5 or z['y']>=v['y']+v['h']-.5,(v,z)
    return vals

def run(b,role,w,scale):
    p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
    a=API(role);cal=fixture(p,a,ROOT,True)
    primary=cal.locator('.tools120 button');extra=cal.locator('.extras120 button')
    if role!='coach':
        expect(primary).to_have_count(0);expect(extra).to_have_count(0)
        assert not a.planner_reads and not a.planner_writes
    else:
        expect(primary).to_have_count(4);expect(extra).to_have_count(3)
        expect(primary.first).to_be_visible();expect(extra.first).to_be_visible()
        prv=bounds(primary,scale,'primary');ex=bounds(extra,scale,'secondary')
        assert len({round(x['x']) for x in prv})==2
        if scale==100:assert len({round(x['x']) for x in ex})==3
        if scale==200 and not BASE:assert len({round(x['y']) for x in ex})>=2
        cal.get_by_role('button',name='一括編集',exact=True).click()
        expect(cal.locator('.panel120 .pick120:visible')).to_have_count(4)
        cal.get_by_role('button',name='未公開の予定（下書き）',exact=False).click()
        expect(cal.locator('.panel120 .pick120:visible')).to_have_count(2)
        assert not a.planner_writes
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    p.locator('#logout20').click()
    expect(primary).to_have_count(0);expect(extra).to_have_count(0)
    p.close();print('PASS',role,w,scale,flush=True)

if __name__=='__main__':
    with sync_playwright() as pw:
        with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
            for w,scale in ((390,100),(320,125),(390,200)):
                for role in ('coach','athlete','parent'):run(b,role,w,scale)
