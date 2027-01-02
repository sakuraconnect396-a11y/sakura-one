"""Existing ranking sharing/viewer cutover tests at both mobile widths."""
import os
from playwright.sync_api import sync_playwright,expect
import ranking_share_cutover_browser as rank
class Width:
 def __init__(self,b,w,s):self.b=b;self.w=w;self.s=s
 def new_page(self,*a,**kw):
  kw['viewport']={'width':self.w,'height':844}
  p=self.b.new_page(*a,**kw);old=p.add_init_script
  def init(*a,**kw):
   if a:a=(a[0].replace('125%',f'{self.s}%'),*a[1:])
   return old(*a,**kw)
  p.add_init_script=init
  return p
with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,s in ((320,125),(390,200)):
   t=Width(b,w,s)
   for r in rank.settings:r['enabled']=False
   p,a,panel=rank.get(t,'athlete');expect(panel.get_by_text('選手に公開されているランキングはありません。')).to_be_visible();assert a.rank_reads==0
   assert not any(path.endswith('ranking_consent_settings_v1') for path,args in a.calls)
   expect(panel.get_by_text('コーチが公開すると、ここから確認できるようになります。')).to_be_visible();p.close()
   rank.viewer_only(t);rank.coach(t);rank.athlete(t);rank.parent(t)
   print('WIDTH PASS ranking privacy/render/settings scope',w,s,flush=True)
