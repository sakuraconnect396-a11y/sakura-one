# SAKURA ONE 開発引き継ぎ
更新: 2026-12-11

## 現状
利用者報告の公開版は v0.34。既存コーチアカウントでログイン成功、練習下書き保存成功との報告あり。独立した再取得・権限テストは未確認。
Codex の練習公開・配信関連ブランチ (codex/coach-training-publish, codex/member-training-calendar, codex/training-publish-fixture 等) が存在する。再開時は最新 main と各ブランチの差分を確認し、重複実装しない。
Supabase: public の全テーブル RLS 有効との確認結果。匿名関数権限の最終結果は未確認。既存プロジェクトにテスト選手あり。別途隔離したテスト環境で権限検証すること。本番個人情報を投入しない。

## 確定追加仕様
- 全陸上種目を均等に扱う。練習分類はコーチがチーム単位で追加・編集・並べ替え・非表示にできる。初期例: ジョグ、インターバル、加速走、スタート、ハードルドリル、跳躍、投てき、競歩、補強、休養。
- 集計項目も自由設定 (距離、本数、回数、時間等)。安定した項目ID、単位、対象種目、数値検証を設計し、非表示後も履歴を保持。単位変更で既存データを誤集計しない。
- 練習量ランキングは競技記録ランキングと分離。対象選手・種目・集計項目・期間をコーチが設定。中長距離は走行距離、短距離はスプリント距離・本数、ハードルは通過台数、跳躍・投てきは本数、競歩は歩行距離など。全種目共通で練習日数・参加率も候補。
- 公開範囲はチーム全体、対象グループ、コーチのみ。ランキング無効化も可能。練習量を競わせることによる過負荷を避ける。追加集計項目を個人成長グラフにも利用。
- 月間練習一覧は日付をタップせず全日程と内容を一覧できるコンパクトな形式。

## 次の実装順
1. 練習メニュー公開・個別配信と選手・保護者閲覧。既存ブランチを活用し、別チーム・退会者・未選択への誤配信を防止。公開操作は原子的に行う。
2. 練習分類・集計項目のチーム別カスタマイズ。
3. 練習日誌・個人成長分析。
4. 競技記録・歴代記録・練習量ランキング。
5. 大会・出欠、月謝、チャット・投票・ノート・アルバム、通知。
6. SAKURA GROW UP で試験運用後、全国展開。

## 開発ルール
最新コードを起点にし、既存機能を維持。SQL変更はマイグレーションとして管理し、実際の適用状況を別途記録。秘密鍵・実データをリポジトリに保存しない。権限検証を伴う機能は隔離環境で検証してから公開。UI更新時はバージョンとサービスワーカーのキャッシュを整合させる。各作業後に本ファイルへ実装・テスト・公開状況、残課題、コミットを追記する。


## 2026-12-11: Approved navigation design
- Coach: six fixed tabs — ホーム / 予定 / 記録 / 連絡 / 管理 / その他.
- Athlete and parent: five fixed tabs — ホーム / 予定 / 記録 / 連絡 / その他.
- 管理 is coach-only: team dashboard, athlete management, fees, makeup approvals, invitations and registration, team settings. Keep server-side authorization independent of tab visibility.
- Home opens after login: coach daily attendance counts and absence reasons, monthly training menu with month navigation; athlete/parent own schedule and absence reporting.
- Existing dashboard is retained under 管理, not the default home. Implement and verify in development branch before publishing a cloud preview. Offline preview is not equivalent to cloud integration.


## Location switching requirement
- Coach can switch all locations or a club-defined location; athlete and parent lists follow selected location. Parent visibility derives from linked athletes, not arbitrary account selection. Support multiple locations per athlete and deduplicate all-location counts. Location names configurable by club (e.g. 世田谷 / 横浜). Extend location filters to attendance, training menus, fees and chat where appropriate; preserve independent authorization and avoid duplicate fee obligations. Athlete/parent access remains limited to own or linked athlete data. Schema, permission model and UI implementation pending.


## Role preview versus production access
- Fictional-data design preview may retain coach/athlete/parent switching for testing only.
- Production must derive views from authenticated membership and server-enforced permissions; no coach impersonation of athlete or parent, no arbitrary account switching. Coach management may display authorized athlete/parent information by location. A parent may switch only among their own linked athletes. Legitimate separately granted memberships must remain independently authorized. Verify role isolation before release.


## Coach individual training review and correction
- Coach can open an authorized athlete's individual planned menus, completed training diary, history and growth charts without impersonating the athlete or parent. Coach may correct objective entry errors (times, distance, etc.), adjust individual planned menus, and add coaching comments. Preserve original athlete-reported subjective condition/fatigue by default; use separate coach comments rather than silently overwriting. Record actor, timestamp, before/after values and correction reason; enforce team-scoped authorization server-side. Define notification and audit visibility before release. Implementation and permission tests pending.

- Owner clarification: correction reason is optional; actor, timestamp and before/after values remain mandatory audit data.

## Ranking privacy — owner requirement
- Training volume rankings (including running distance) support per-athlete named, anonymous, or excluded participation. Excluded athletes do not occupy ranks; personal totals and authorized coach management remain available.
- Owner approved: excluded until an explicit preference is saved. Owner approved athlete/linked guardian preference management; resolve minor consent and conflicting preferences before release. Coach management access is separate from shared ranking visibility.
- Enforce disclosure server-side: anonymous shared results must not include athlete IDs, names or other identifying metadata; excluded results must not be returned. Consider inference in small groups and changes of preference. Separate competition/historical record consent from training volume preferences. Test independent roles and cross-team access before release.

- Implementation default: one training-volume visibility preference per athlete across aggregation periods; no implicit publication. Shared ranking endpoint must apply the preference before returning results. Preference changes must take effect on subsequent reads.

- Owner approved the three visibility choices and opt-in default. For conflicting athlete/guardian choices, proposed implementation uses the more restrictive preference until consent rules are finalized; no coach override of shared visibility. Implement and test server-side before enabling shared rankings.

## Ranking scope and location model
- Ranking UI offers all-team scope and a location-specific scope. Location-specific scope remains disabled until location master data, athlete assignments and training-log location attribution are migrated and tested.
- Team locations are configurable; athletes may belong to multiple locations. A log must be attributed to one actual training location to avoid duplicate totals. Legacy logs without location attribution remain in all-team totals but are excluded from location-specific totals until backfilled.
- Location assignment and management are coach-only, with team-scoped RLS. Verify all-team de-duplication, historical data backfill, and cross-team isolation before enabling.

- Implemented initial coach UI for creating/deactivating team locations and assigning multiple locations to individual athletes. UI expects `team_locations` and `athlete_locations` tables; SQL remains a draft and has not been applied. Location-specific ranking remains disabled until migration, historical attribution, and tests are complete.

## Future expansion backlog — owner ideas, 2026-12-11
Deferred: not required for the current club-team release. Do not implement or enable these features yet.
- Camera capture of printed blood test reports, extract values, units and test dates, and store longitudinal records after user verification. Likewise capture body-composition, weight, body-fat, bone density, muscle mass and strength measurement reports; retain measurement method and source context. Allow authorized coaches to review only explicitly shared data. Proposed safeguards: granular revocable consent, appropriate guardian consent for minors, least privilege, private storage, access auditing, deletion/export, OCR error checks, and no automatic medical diagnosis. Review privacy/legal obligations before launch.
- Individual/general runner accounts without club membership: friend requests and mutually accepted friendships, friend-group running-distance rankings with named/anonymous/excluded opt-in visibility. Monetization remains undecided; explore free basic features and optional paid functionality later, without assuming pricing or enabling charges.
- Running coaches can maintain their own training diary and optionally participate in rankings without impersonating athletes. Preserve coaching role separately from personal runner profile and apply the same ranking consent rules.
- Allow club owner/authorized administrator to invite additional coaches and grant/revoke appropriately scoped coaching permissions as the club grows. Proposed role distinction: owner/admin, coach, assistant coach; define access by team/location and sensitive data category, audit permission changes, prevent self-escalation and loss of the last owner. Exact role structure remains undecided.

- Next active milestone: attribute each training diary entry to its actual practice location. Rollout checklist: `docs/location-training-log-rollout.md`. The existing location SQL is only a draft; current catalog inspection did not find `training_logs.location_id`, and current create/edit RPC definitions were not retrievable from the queried catalog. Do not modify or apply those RPCs until their definitions and grants are verified. Keep location ranking disabled until attribution and authorization tests pass.

## Owner release workflow clarification
- Do not publish a separate preview or increment its version after every individual feature. Continue implementing and testing in the development branch; use an isolated preview only when useful for a meaningful milestone or requested by the owner.
- Prioritize integrating completed, tested features into the actual SAKURA ONE authenticated app, not just the fictional-data preview. At coherent milestones, reconcile with latest main, verify database migrations and independent role permissions, and obtain any required production deployment approval. Preserve existing production functionality and data. Report actual implementation versus preview-only features and remaining blockers.

## Diary condition fields — owner decision
- Simplify subjective diary inputs to two optional 1–10 scores: training intensity (1 easy, 10 extremely hard) and overall condition (1 very poor, 10 very good, incorporating fatigue and general physical condition). Remove the separate fatigue input from new UI; preserve historical fatigue values, without automatically converting or deleting them. Do not use an unanswered score as a default numeric value. Update create/edit/read flows and validation together before release. Weight remains deferred pending privacy review; duration/load remain opt-in per prior specification.

## Ranking school categories — owner decision
- Club competition rankings use elementary school, junior high school and senior high school categories rather than individual grades. Current coach-only active ranking uses existing grade text to derive these categories; unrecognized grades are excluded until corrected. Preserve original grade fields. Historical ranking must eventually use category at the time of the result, not current school status; category snapshot and consent controls remain unimplemented.
- Deferred national individual-runner edition: elementary, junior high, senior high, general/adult and masters categories; friend-based rankings rather than unrestricted public rankings. Friend consent, visibility, age/category rules and masters subcategories remain to be designed. Do not release this feature with the current club version.

- Owner clarification: separate male and female competition rankings within each school category, and likewise within general/adult and masters categories in the future individual edition. Rank by event, competition category and school/age category. Current athletes schema has no competition-sex category column; add explicit configurable registration and historical result category snapshots in a reviewed migration. Never infer category from name or appearance; unclassified records must not be mixed into male/female rankings. Historical sharing remains disabled pending consent and permission tests.

- Owner clarification: apply the same school and male/female competition categories to running-distance rankings as well as competition-result rankings. Preserve day/week/month/year periods, all-team/location scope and named/anonymous/excluded opt-in privacy. Future individual/friend edition additionally supports general/adult and masters categories. Apply category filters server-side before ranking and disclosure; do not infer sex from names, do not expose anonymous athlete identifiers, and exclude unclassified entries from category-specific results. Define category attribution for periods spanning school transitions before release. Existing shared-distance RPC and UI require updates and permission tests; this is a specification change only.

## Annual grade progression and graduation workflow — owner requirements
- Annual grade progression on April 1 (Japan school year). Allow coach review, individual changes and multi-select bulk changes for large teams. Preserve historical competition categories and original records; make progression idempotent per school year, with review and audit trail. Do not automatically withdraw graduating senior-high students.
- Ask graduating high-school third-year athletes about next-year participation: continue as athlete, coach, manager, graduate/withdraw, or pending. Proposed workflow: collect intentions separately from actual role changes; authorized owner/admin explicitly approves any coach/manager appointment, never grant privileged roles merely from a survey answer or bulk grade update. Manager permissions must be separately defined with least privilege. Preserve historical athlete identity and records, revoke outdated access as appropriate, and handle minor safeguarding. Bulk operations need preview, explicit confirmation and per-athlete outcomes. Implementation pending.

## SAKURA GROW UP alumni lifetime benefit — owner decision
- Verified SAKURA GROW UP graduates alone receive lifetime free access to SAKURA ONE paid individual-user features, including after leaving the club and continuing as university, corporate-team, general or masters athletes. This is a first-party club benefit, not an automatic benefit for graduates of other clubs.
- Proposed implementation: authorized owner verifies graduation and grants an account-linked lifetime entitlement on the backend, independent of club membership and role; no subscription expiration or automatic charges for covered features. Preserve access to personal records subject to privacy/export rules; entitlement does not grant access to former club private data, coaching privileges, or paid club-management licenses. Record issuance and audit history; prevent self-issuance, transfer, or impersonation. Exact qualifying graduation criteria and scope of future separately priced services remain to be decided before commercialization. No billing or entitlement implementation yet.

- Owner clarification: both competition and running-distance rankings must offer independent all-school and all-sex filters, including overall mixed rankings. Never mix incompatible event specifications/units; preserve opt-in visibility for distance rankings. Current competition UI implements all/all filters for classified school athletes only; missing category handling, historical snapshots and shared distance integration remain pending.

## Overall ranking filters — owner decision
- Independent overall school, gender and location filters for competition and distance rankings, default overall. Current competition code already has all-school/all-gender selectors; excludes unclassified records provisionally. Overall competition rankings must not mix incompatible event specifications. Shared distance SQL draft now accepts school/category/location filters, applies consent before rank, uses actual log location and suppresses groups below three as a preliminary privacy safeguard. The minimum group size is a proposed safeguard, not owner-confirmed and does not prevent inference by differencing. SQL is not executed or tested; UI connection, canonical distance, period category snapshots, consent/role tests and release review remain pending.

- Owner clarification: collect transition intentions from elementary grade 6 and junior high grade 3 using only three choices: continue club activity, graduate, undecided. Senior high grade 3 retains five choices: continue as athlete, coach, manager, graduate, undecided. Other grades follow normal annual progression. Do not automatically promote transition-year athletes or terminate memberships based solely on survey responses; coach review and authorized role approval remain required. Update the existing grade-review preview to separate all three transition years before enabling bulk writes. Survey implementation pending.

- Owner clarification: graduation/transition intention responses must be available throughout the school year, not only at year-end, particularly for senior-high athletes retiring after inter-high qualifying meets or other final competitions. Allow intended activity end date and revisions before final approval. Keep competition retirement, club graduation, membership/access termination, fee cessation and any coach/manager appointment distinct; no automatic privilege changes or termination from a survey alone. Authorized review of effective dates and final decisions is required. Implementation pending.

- Owner clarification: midyear withdrawal must be available for athletes of every grade, including elementary and junior-high students. Separate ordinary withdrawal requests from transition-year intention surveys. Proposed workflow: athlete/linked guardian requests desired end date with optional reason; coach reviews effective date and fee cessation under club rules; permit cancellation before approval; distinguish ordinary withdrawal from verified graduation and do not automatically grant alumni lifetime entitlement. Preserve personal records and terminate former-team access at the appropriate effective date. No immediate membership or billing changes from submission alone. Implementation pending.
