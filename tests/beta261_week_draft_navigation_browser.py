"""Family weekly initial setup must not silently discard unsaved edits when navigating."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta259_required_setup_browser import mount,choose,save,pending_setup
from beta201_parent_home_scope_browser import API as MultiAPI,start,TEAM_A,TEAM_B
from urllib.parse import urlsplit,parse_qs
BASE='--baseline' in sys.argv

def week_draft(b,role):
 p,a,cal=mount(b,role);card=p.locator('#setupAttention259');badge=p.locator('#setupNavBadge259');target=lambda id:card.locator('[data-setup-target259="'+id+'"]')
 if role=='coach':
  p.locator('#scheduleTab49').tap();expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','schedule');p.close();return
 expect(target('a')).to_be_visible();target('a').tap();w=cal.locator('.week90');expect(w.locator('form')).to_be_visible()
 choose(w,'weekly','secondary_plus',('火曜',));assert not a.writes
 if BASE:
  p.locator('#homeTab45').tap();expect(card).to_be_visible();target('a').tap();expect(w.locator('form')).to_be_visible();expect(w.get_by_label('通い方（必須）')).to_have_value('');print('BASELINE unsaved setting lost on home shortcut round trip',role,flush=True);p.close();return
 expect(w.locator('[data-week-draft261]')).to_be_visible()
 dialogs=[]
 def decline(d):dialogs.append(d.message);d.dismiss()
 p.on('dialog',decline)
 p.locator('#homeTab45').tap();expect(w.locator('form')).to_be_visible();expect(w.get_by_label('通い方（必須）')).to_have_value('weekly');expect(w.get_by_label('火曜',exact=True)).to_be_checked();assert dialogs and '入力' in dialogs[-1]
 p.locator('#scheduleTab49').tap();expect(w.get_by_label('火曜',exact=True)).to_be_checked();assert len(dialogs)==1
 w.get_by_role('button',name='曜日と出欠を再取得').tap();expect(w.get_by_label('火曜',exact=True)).to_be_checked();assert len(dialogs)==2
 if role=='parent':
  cal.get_by_label('選手の表示').select_option('sibling');expect(cal.get_by_label('選手の表示')).to_have_value('a');expect(w.get_by_label('火曜',exact=True)).to_be_checked();assert len(dialogs)==3
 p.remove_listener('dialog',decline)
 a.mode='success';save(w).tap();expect(w.locator('summary')).to_contain_text('週1・中学生以上・火');assert len(a.writes)==1;expect(w.locator('[data-week-draft261]')).to_be_hidden()
 p.locator('#homeTab45').tap();expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','home');assert len(a.writes)==1
 if role=='parent':
  expect(target('sibling')).to_be_visible();target('sibling').tap();expect(w.locator('form')).to_be_visible();expect(cal.get_by_label('選手の表示')).to_have_value('sibling');choose(w,'weekly','secondary_plus',('火曜',))
  p.once('dialog',lambda d:d.accept());p.locator('#homeTab45').tap();expect(card).to_be_visible();target('sibling').tap();expect(w.get_by_label('通い方（必須）')).to_have_value('');assert len(a.writes)==1;pending_setup(p)
 p.close();print('PASS cancel navigation preserves edits, confirmed discard, save, sibling and setup status',role,flush=True)
def team_change(b):
 class API(MultiAPI):
  def respond(self,r):
   u=urlsplit(r.request.url);q=parse_qs(u.query)
   if u.path=='/rest/v1/practice_week_090':
    assert r.request.method=='GET';return r.fulfill(json=[])
   if u.path=='/rest/v1/athletes' and q.get('team_id')==['eq.'+TEAM_B] and q.get('select')==['id,name,status,user_id']:
    return r.fulfill(json=[dict(id='d',name='架空Ｂ',status='active',user_id='fake-child-user')])
   return super().respond(r)
 a=API();p=start(b,a);card=p.locator('#setupAttention259');target=card.locator('[data-setup-target259="a"]');expect(target).to_be_visible();target.tap()
 cal=p.locator('#seasonSchedule037');team=cal.get_by_label('チーム',exact=True);expect(team).to_have_value(TEAM_A)
 w=cal.locator('.week90');expect(w.locator('form')).to_be_visible();choose(w,'weekly','secondary_plus',('火曜',))
 p.once('dialog',lambda d:d.dismiss());team.select_option(TEAM_B);expect(team).to_have_value(TEAM_A);expect(w.get_by_label('火曜',exact=True)).to_be_checked()
 p.once('dialog',lambda d:d.accept());team.select_option(TEAM_B);expect(team).to_have_value(TEAM_B);expect(w.locator('summary')).to_contain_text('架空Ｂ');assert a.writes==0
 p.close();print('PASS different team cancel preserves original scoped draft; confirmed discard never writes',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for r in ('coach','athlete','parent'):week_draft(b,r)
   if not BASE:team_change(b)
