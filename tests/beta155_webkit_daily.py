"""Supplemental mobile WebKit daily workflow. Synthetic only, not hardware."""
import sys
from playwright.sync_api import sync_playwright
import beta127_home_actions_browser as home
import beta129_parent_family_fees_browser as fees
import beta132_coach_diary_review_browser as review
import beta134_diary_sheet_browser as sheet
import beta135_attendance_makeup_browser as attendance
import chat_push_beta125_browser as push
ROLES=('coach','athlete','parent')
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.webkit.launch() as b:
   for role in ROLES:
    home.run(b,role);fees.run(b,role);sheet.calendar(b,role)
   review.coach(b);attendance.coach(b)
   for role in ('athlete','parent'):
    review.member(b,role);sheet.member(b,role);attendance.member(b,role)
   for role in ROLES:push.test(b,role)
 print('PASS supplemental WebKit home, privacy/fees, diary review/sheet, attendance and device permission simulation')
