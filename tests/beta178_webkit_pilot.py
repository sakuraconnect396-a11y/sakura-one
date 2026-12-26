"""Supplemental Linux WebKit rehearsal on the current exact beta, never live Auth.
Run with checked-out deployed beta dist as argument. Not physical iPhone Safari.
"""
import sys
from playwright.sync_api import sync_playwright
import beta169_member_pb_unify_browser as pb
import beta170_diary_month_filter_browser as diary
import beta171_chat_compact_browser as chat
import beta172_poll_filter_browser as poll
import beta173_parent_fee_priority_browser as fee
import beta174_upcoming_attendance_browser as attendance
import beta176_parent_notes_retry_browser as notes
import beta177_invite_readback_browser as invite
import beta178_notification_open_browser as notice
import chat_push_beta125_browser as push
ROLES=('coach','athlete','parent')

def enrollment(b):
 for role,mode in [('parent','lost'),('parent','no_commit'),('parent','ack_fail'),('parent','sibling'),('parent','logout'),('athlete','denied'),('coach','denied')]:invite.test(b,role,mode)
 for role in ROLES:
  for mode in ('cold','inflight','module'):notice.test(b,role,mode)
 for mode in ('loggedout','unlinked','retry','navigation'):notice.test(b,'parent',mode)
 for role in ROLES:push.test(b,role)

def daily(b):
 for role in ROLES:fee.run(b,role);attendance.run(b,role);diary.run(b,role)
 for role in ('athlete','parent'):pb.run(b,role)

def contact(b):
 for role in ROLES:chat.run(b,role);poll.test(b,role)
 notes.test(b)

if __name__=='__main__':
 group=sys.argv[2] if len(sys.argv)>2 else 'all'
 assert group in ('all','enrollment','daily','contact')
 with sync_playwright() as pw:
  with pw.webkit.launch() as b:
   print('Linux WebKit',b.version,flush=True)
   for name,fn in (('enrollment',enrollment),('daily',daily),('contact',contact)):
    if group in (name,'all'):fn(b)
 print('PASS synthetic Linux WebKit',group,flush=True)
