# Codex handoff — SAKURA ONE 0.35 — 2026-12-11 JST

## Owner priority
Finish and release 0.35 safely before adding features. Owner wants actual code/test results, not repeated progress-only replies or individual preview releases. Keep existing mobile-first UI and agreed workflows. Read AGENTS.md and SAKURA_ONE_SPEC.md in full.

## Starting point
- Draft PR #24: https://github.com/sakuraconnect396-a11y/sakura-one/pull/24
- Branch chatgpt/custom-training-kind-prototype; last tested head 54b74d13120ebfacaf18119dc73720530ffd6c27. Recheck current head and main before editing.
- Last reported public version 0.34; branch 0.35-dev. Verify actual deployed version, do not assume.
- Separate pilot PR #19 codex/pilot-staging and member-transition branch contain work; reconcile deliberately, never overwrite newer main or merge older prototype wholesale.
- Latest code: 49b41274555f159df403d09dfc84adee531f74f9 adds direct coach objective edit guard in drafts/training_log_corrections.sql; 840b04f8baa81fa4ebd0dba53925833b613f4a0d extends fixture; 2579281c77ebc0e9e4b6300215db2c7b5daa804d adds tests/correction_checks.sql; 54b74d13120ebfacaf18119dc73720530ffd6c27 wires CI.
- Verified GitHub Actions on last tested head: Training static 48775904447, Diary REST authorization 48775904467, Makeup isolated 48775904477, Diary isolated integration (including correction checks) 48775904455, Ranking isolated 48775904400: all completed success. Synthetic fixtures and signed test JWTs, NOT real Supabase Auth/browser E2E or production verification.

## Release gate / next actions
1. Inspect actual schema-only catalog, current main, current PR diff and deployment. No secrets or actual children's data in tests. Check current production grants and every privileged legacy RPC that can modify training_logs: the new guard blocks direct authenticated coach updates, but privileged RPCs may bypass it. Validate optional reason, no-op, stale/concurrent edit, revoked roles, no cross-team data, audit integrity. If needed replace guard with reliable database audit trigger that records real before/after/actor without duplicate rows. Existing correction tests passed; do not claim broader coverage than tested.
2. Review ordered migrations 202612110001–009 and SQL drafts: training_diary_scores, athlete_competition_category, team_locations, training_ranking_preferences, shared_distance_ranking, makeup_requests_schema/submit/decide, training_log_corrections. Resolve dependencies, grants and private schema exposure. Consolidate into versioned reviewed migration(s), with rollback/backup plan; validate on isolated production-compatible schema. Current production was previously observed without these new tables/columns; recheck. No production DB changes performed by this handoff.
3. Resolve canonical distance source (custom diary metric vs training_logs.distance_km) and actual practice location attribution before enabling shared distance ranks. Keep all-school/all-gender views and compatible event/unit rules; protect historical names and consent. Previously observed legacy get_team_rankings historical access may leak departed athletes' names; verify and fix before exposing it. Test actual competition submit/approve and location assignment.
4. Run real test Auth accounts (coach/athlete/linked parent/unlinked parent/other team/anon/revoked) in isolated staging, mobile/browser flows, migration compatibility, PWA install/offline/logout/privacy. Preserve UI. Reconcile divergent main and PR, rerun all checks.
5. Obtain owner approval for actual production migration/deploy as required by AGENTS.md; do not deploy prematurely. Once gates pass, update index version and service worker cache together to 0.35, verify GitHub Pages deployment and public app functionality. Report evidence and any remaining blockers.
6. Graduation/withdrawal/annual promotion, general runner features, additional new functionality are deferred until 0.35. Preserve separate work.

## User communication
Japanese, concise, concrete changes/commits/tests, no repeated "almost done", no preview for every small change. Do not claim background work or release without evidence.

## Latest verified combined migration milestone
- Main's unique preview/index.html preserved byte-for-byte at 08b5265f04ac25fbb62b501341d6ee5c053dac59 (blob aa97636b61789bec0f90c349bcc60d213a0b7995). This does not merge main ancestry.
- Combined synthetic fixture and workflow added at af0a619e2cdf4d9ae6302249d8191ae329ac7d16 and f0f86a9ab0fff07fd20c496961ebfe149adc20e3.
- All six Actions runs on f0f86a9ab0fff07fd20c496961ebfe149adc20e3 completed successfully: combined schema 48784695563, static 48784695117, REST 48784695054, diary/corrections 48784695115, ranking 48784695254, makeup 48784695098. Combined workflow applies all nine migrations and nine draft SQL files to one disposable synthetic DB, then runs diary and correction checks; ranking and makeup behavior are still tested separately. This is not production schema compatibility or real Auth/browser verification.
- Next: read-only production schema compatibility and full staging tests, resolve distance attribution and ranking privacy, then owner-approved release. No production changes.

## Release-validation branch
- `codex/035-release-validation` includes PR #24 and the reviewed main baseline. It adds the coach diary write guard and mobile invite fix, plus reproducible zero-cost Auth/PostgREST checks.
- Use free Supabase and GitHub Pages or local containers only. Obtain owner approval before any cost, production migration, or production deployment.
- `drafts/protect_historical_competition_rankings.sql` is an unapplied candidate. Preserve the existing RPC signature and active ranking; temporarily exclude past members from historical results until a consent policy is approved. Synthetic ranking tests cover non-member and anonymous denial and excluding departed competitors without altering active best-record ordering.
- Before production approval, align the migration bundle with the live schema in an isolated environment, confirm the canonical distance and venue sources, and validate remaining role-specific browser flows. No production writes or deployment were performed.

- 0.35 combined release validation leaves `shared_distance_ranking.sql` unapplied. Its standalone SQL tests remain in Ranking isolated checks. The candidate stores optional custom metrics but does not use them to populate the canonical `training_logs.distance_km` or actual `location_id` during diary save. Do not infer a destination from an athlete's memberships or silently merge free-form metrics into the official total. Reconsider the shared RPC only after the save and aggregation contracts are aligned and validated.
- The combined fixture now reproduces the observed production foreign keys for memberships, athletes, events and attendance, and the unique athlete/team/user and event/team/id keys. The migration suite passed with these constraints. The browser smoke test uses mocked HTTP to verify an athlete can create a diary and a linked parent can read it without edit controls. Local Supabase Auth/PostgREST tests remain separate. A complete production schema clone or integrated role/browser run on a hosted test project has not been performed.
- Local browser integration now passes with real isolated Supabase Auth and PostgREST: coach roster, athlete diary write, linked parent's read-only access, unlinked parent's isolation, revoked membership, and logout. Unrelated modules return empty fixture responses. Run with `SAKURA_TEST_AUTH_BROWSER=1 bash tests/run_diary_local_auth.sh`. Full production-schema clone, hosted staging and release approval remain outstanding.
