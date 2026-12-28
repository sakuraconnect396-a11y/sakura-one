"""Beta162 to beta163: unify app cards/headings in the existing SAKURA pink palette.
Only screen CSS; keep semantic status colors, input contrast, behavior and print.
"""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a1877a0d7e8e57c84db42a808133d24695c2a692804787295f60c45c3d2ed781'
s=p.read_text()
style=r'''<style id="pinkTheme163">
@media screen{
/* Use the same soft pink as the established record/admin menu. White paper
   output, true logo colors, calendar state markers and status badges stay intact. */
body:not(.demo20){background-color:#fff5f9}
#cloud20{--sakura-pink-bg163:#fff5f9;--sakura-pink-surface163:#fff0f6;--sakura-pink-field163:#fff8fb;--sakura-pink-head163:#fae9f1;--sakura-pink-border163:#e9c7d7;--sakura-pink-text163:#84244b}
#cloud20 #account20 #cloudNav49{background-color:var(--sakura-pink-bg163);border-top-color:var(--sakura-pink-border163)}
#cloud20 #account20 #cloudNav49 button[aria-pressed=true]{background-color:#f9e1ed}
#cloud20 #account20 :is(.homeCard52,.card,.item,.diary036,.fee-card-v1,.fee-family-child-v1,.family-diary-card-v1,.goal-card146,.athlete-meets-v1,.meet-card147,.schedule-row037,.schedule-editor037,.panel120,.reflection-history-card148,.injury-card149,.reflection-status-card150,.rank-v1-card,.trend143,.contactCard156,.family-record-link-v1,.rosterCard158,.rosterIndividual158,.rosterTools158,.diary-calendar-entry-v1,.diary-sheet-row134,.athlete-daily-list-v1,.diary-form036,.stat,.pb92){
 background-color:var(--sakura-pink-surface163);border-color:var(--sakura-pink-border163)
}
#cloud20 #account20 :is(#notices48,#events46,#rankingMenuV1,#diary39,#competition56,#rankingShareCoachV1,#teamRanking68,#ranking41,#historicalRanking68,#chatPushPanelV1,#teamChat052,#athleteFilters30,#form21,#menuList23,#dashboard51){
 background-color:var(--sakura-pink-surface163)
}
#cloud20 #account20 .rank-menu-body-v1>details,#cloud20 #account20 #athleteEventPicker157 details{
 background-color:var(--sakura-pink-surface163);border-color:var(--sakura-pink-border163)
}
#cloud20 #account20 details>summary:not([data-kind]):not([data-break]){
 background-color:var(--sakura-pink-head163);border-radius:inherit
}
#cloud20 #account20 :is(#teamNotes052>label,#teams20>p,#locationRows58 .site105 label,#seasonSchedule037 .week90 fieldset label){
 background-color:var(--sakura-pink-field163);border-color:var(--sakura-pink-border163)
}
#cloud20 #account20 :is(#teams20>p,#teamNotes052>label){border-radius:10px}
#cloud20 #account20 #locationAdmin58{
 background-color:var(--sakura-pink-surface163);border:1px solid var(--sakura-pink-border163);border-radius:14px;padding:12px;margin:12px 0;min-width:0
}
#cloud20 #account20 #locationAdmin58>h2,
#cloud20 #account20 :is(.contactCard156,.homeCard52,#events46,#athleteFilters30)>h2,
#cloud20 #account20 :is(.contactCard156,#events46)>h3{
 color:var(--sakura-pink-text163);background-color:var(--sakura-pink-head163);padding:10px;border-radius:9px;margin:0 0 10px
}
#cloud20 #account20 #scopedChatV1{background-color:var(--sakura-pink-surface163);border-color:var(--sakura-pink-border163)}
#cloud20 #account20 #scopedChatV1 :is(.chatTitle161,.chatHistoryTop161){
 background-color:var(--sakura-pink-head163);color:var(--sakura-pink-text163);padding:10px;border-radius:10px;border:0
}
#cloud20 #account20 #scopedChatV1 :is(.scoped-chat-compose-v1,.chatMessage161,.chatMessage161 details){
 background-color:var(--sakura-pink-field163);border-color:var(--sakura-pink-border163)
}
#cloud20 #account20 #scopedChatV1 .chatMessage161[data-chat-mine161=true]{background-color:#fbe3ee}
#cloud20 #account20 #scopedChatV1 .chatSetting161{background-color:var(--sakura-pink-field163)}
#cloud20 #account20 :is(input:not([type=checkbox]):not([type=radio]):not([type=hidden]):not([type=range]):not([type=color]):not([type=file]),select,textarea){
 background-color:var(--sakura-pink-field163);border-color:var(--sakura-pink-border163);color:#21151d
}
#cloud20 #account20 :is(#logout20,.familyQuickV1 button,#familyQuickV1 button,#member22 .family-record-link-v1):not(.primary):not([data-kind]):not([aria-pressed=true]){
 background-color:var(--sakura-pink-field163)
}
#cloud20 #account20 #chatIncomingAlertV1:not([hidden]){background-color:#fff0f6}
#cloud20 #account20 .warn120{background-color:#fff4de;color:#803900}
/* Notification badges, attendance state, calendar items, error text and
   disabled control opacity/behavior are intentionally untouched. */
}
</style>'''
assert s.count('</head>')==1 and s.count('更新162')==1
p.write_text(s.replace('</head>',style+'</head>').replace('更新162','更新163'))
