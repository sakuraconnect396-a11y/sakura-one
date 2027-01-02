"""Run existing competition shortcut/receipt suites at both mobile widths."""
import os,sys
from playwright.sync_api import sync_playwright
from ux393_competition_shortcut_focus_browser import Width
import beta203_athlete_best_home_browser as athlete
import beta201_parent_home_scope_browser as parent
import beta166_development_unify_browser as coach
import beta169_member_pb_unify_browser as member
import beta220_competition_receipt_retry_browser as receipt
with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,s in ((320,125),(390,200)):
   a=Width(b,w,s)
   athlete.test(a);athlete.filtered(a,'single');athlete.filtered(a,'paused');athlete.filtered(a,'single','parent');athlete.paused(a)
   coach.run(a);coach.run(a,True)
   member.run(a,'athlete');member.run(a,'parent')
   parent.run(a)
   receipt.test(a)
   print('WIDTH PASS competition shortcuts/receipts',w,s,flush=True)
