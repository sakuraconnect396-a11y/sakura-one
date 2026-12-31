"""Existing three-role PB overview: keep long time values together at large fonts."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta145_competition_filters_browser import API

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
def metrics(node):
 return node.evaluate("""e=>{const r=document.createRange();r.selectNodeContents(e);
   return {text:e.textContent,width:e.clientWidth,lines:new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size,
    font:parseFloat(getComputedStyle(e).fontSize),columns:getComputedStyle(e.parentNode.parentNode).gridTemplateColumns.split(' ').length}}""")

def run(b,role,w,s,engine):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);seed=a.records[0]
 a.records=[
  dict(seed,id='m',competition_name='架空大会',competition_date='2026-12-10',result_value=11234.25,event='マラソン'),
  dict(seed,id='j',competition_name='架空大会',competition_date='2026-11-10',result_value=14.12,event='三段跳',result_unit='meters'),
  dict(seed,id='p',competition_name='架空大会',competition_date='2026-10-10',result_value=7654,event='十種競技',result_unit='points'),
  dict(seed,id='faster-pending',competition_date='2026-11-10',result_value=9000,event='マラソン',approval_status='pending'),
  dict(seed,id='slow',competition_date='2026-12-10',result_value=11500,event='マラソン')]
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 grid=panel.locator('.pb145-grid');expect(grid.locator('.pb145-card')).to_have_count(3)
 card=grid.locator('.pb145-card').filter(has_text='マラソン');strong=card.locator('strong')
 expect(strong).to_have_text('3:07:14.25');expect(card).to_contain_text('2026年12月10日')
 expect(grid.locator('.pb145-card').filter(has_text='三段跳')).to_contain_text('14.12 m')
 expect(grid.locator('.pb145-card').filter(has_text='十種競技')).to_contain_text('7654 点')
 m=metrics(strong)
 if w==390 and s==200 and BASE:
  assert m['columns']==2 and m['lines']>1,m
 else:
  assert m['columns']==(2 if w==390 and s==100 else 1) and m['lines']==1,m
 assert m['font']>=16*s/100
 before=len(a.reads)
 if w==390 and s==100:
  # Adjust text on the current screen. Reflow without new data load.
  p.evaluate("document.documentElement.style.fontSize='200%'")
  scaled=metrics(strong)
  assert scaled['columns']==(2 if BASE else 1),scaled
  assert (scaled['lines']>1 if BASE else scaled['lines']==1),scaled
  p.evaluate("document.documentElement.style.fontSize='100%'")
  assert metrics(strong)['columns']==2
 if role=='parent' and w==390 and s==200:
  card.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150)
  card.screenshot(path=f'/tmp/ux361-{engine}-{"old" if BASE else "new"}.png')
 # Existing history filters remain independent of PB and do not request data.
 panel.get_by_label('記録の種目').select_option('三段跳')
 expect(panel.locator('[data-competition-record]:visible')).to_have_count(1)
 expect(grid.locator('.pb145-card')).to_have_count(3)
 assert len(a.reads)==before and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(p.locator('.pb145-card')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0)
 print('BASE' if BASE else 'PASS',role,w,s,m,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,125),(390,100),(390,200)):run(b,role,w,s,engine)
