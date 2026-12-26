"""Linux WebKit supplemental mobile simulation, not physical iPhone/Safari."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import beta155_invite_browser as invite
import beta155_roster_locations_browser as locations
import beta154_roster_link_browser as links
import beta142_reviewed_exit_browser as exit_test
import beta145_competition_filters_browser as pb
import beta147_meet_summary_browser as meets
ROOT=Path(sys.argv[1]).resolve()
ROLES=('coach','athlete','parent')
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.webkit.launch() as b:
   invite.test(b)
   for f in (locations.run,links.run,pb.run,meets.run):
    for role in ROLES:f(b,role)
   links.no_guardians(b)
   for role in ROLES:exit_test.run(b,role,ROOT)
 print('PASS supplemental WebKit mobile invite, role/scope, roster, PB, competition and reviewed exit')
