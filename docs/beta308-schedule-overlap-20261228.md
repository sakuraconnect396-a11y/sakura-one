# β308 — duplicate event revisions at offset page boundaries

## Evidence
A competitor review noted duplicate events. In exact β307, the fictional authorized team-events query returned 200 rows, then the same event ID in the next page with a changed title/time. The calendar showed two entries for the same ID in all 3 roles. For the home practices query, the same ID with two different start times also showed two cards for coaches and athletes. This is a reproducible page-overlap case, not evidence that a real team has duplicate rows.

## Change
In the shared event read helper `scheduleRows037`, for a team_events projection carrying the event primary key, reject duplicate or missing IDs and malformed page shapes before returning the assembled list. Do not choose an arbitrary event revision or silently reduce data to a plausible but incomplete view. Existing calendar and home partial-read warnings and verified retry controls remain; coach planner and attendance lists use the same helper. Existing title/site visual aggregation, distinct appointment IDs, role filtering, RLS, API, writes, and database data are otherwise unchanged. This detects observed overlap, not every concurrent offset-pagination gap and not an atomic snapshot. Reopening/retrying performs a fresh read; no automatic submission or event deletion.

## Isolated verification
- Exact β307 calendar baseline, coach/athlete/parent: duplicate ID shown twice; home coach/athlete: duplicate practice cards.
- β308, synthetic 201 returned rows with one overlapping ID; existing retry obtains distinct valid IDs. Three roles on calendar and coach/athlete home, 320px/125% and 390px/200%, Chromium and WPE WebKit; scoped roster/filter and logout preserved, no writes. No real athlete, DB, Auth, notification, production or payment changes.
- Index SHA256 6aa3f0597e08414ff5ebe252ad21299f0e9316bf5879c78bde29cd8c642a7513; artifact SHA256 0040310de3be9d2778ae9a610bce4251c2aba854b92418320bc1e8c852b14d6e. 128 files, index only changed. Base β307 source eaa18a7bb00cdd66e90b12010e40d6ebc95e0865, index 7467ebd78ea2d8bd0251bf3fd905407581e4e2cf0216960b02dc8b2a7f9db8f0.
- Exact β307 additional audit: β157/159/160/186/187-calendar/190/191/204/222/243/249/251/253/255/258/271/277, 17 suites × Chromium/WPE passed, old Chrome-only launch adapted in isolated copy. Candidate regressions β190/204/222/249/251/255/260/286/289/301 all 10 suites × both engines passed unchanged. Exact auth release gate 20/20 passed.
