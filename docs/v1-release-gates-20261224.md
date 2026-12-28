# SAKURA ONE 1.0：未接続部分のリリース判定（12/24 07:22 JST）
画面の改善と実環境の有効化を分ける。β104はログイン版の既存操作改善＋ランキング公開の架空デモ。実DBの追加権限/新API・本番ブランチは変更していない。各候補は単一統合パッチに保存。GitHub #111/#112から先の統合は承認待ち。GPSは1.1以降、バックアップはオーナーPC担当。

| 機能 | 今できていること | 実環境の残り |
|---|---|---|
| ランキング | コーチの既存順位の読みやすさ、最新β104と月謝との統合候補、選手公開ON/OFF、同意、旧共有距離API遮断、架空Auth/REST＋SQL | カタログ、バックアップ復元、`drafts/team_ranking_visibility_v1.sql` と切替UIを隔離実Authで検証。本人/親の同意、公開停止、旧端末API、他チーム、既存コーチランキング。新公開設定は未有効 |
| 月謝 | 保護者表示はβ、コース/価格/兄弟割、設定の同期・発行・受領/取消・金額選手非表示は隔離候補 | `scripts/check_beta_fee_enrollment_v1.sql`、`check_beta_fee_settings_extended_v1.sql`、`check_beta_family_course_age_v1.sql`。コース登録/割当/価格・期限/内訳/受領・保護者同期のDB/API不足は未導入。実Authで同一請求・過去請求不変、権限、兄弟切替。自動生成は別検証 |
| ノートの選手/保護者別 | 既存共通ノートβ、別公開先は `drafts/team_note_audience_v1.sql` と架空デモ | `scripts/check_beta_note_audience_v1.sql`、旧ノートを共通として維持、選手/親別RLS、紐付け解除、公開先変更と旧クライアントの遮断。最新βのノートページング/失敗回復との統合を次回優先 |
| ノート画像 | 画像圧縮・preview・取り下げ/容量・mock serverとSQL、架空デモ | 上の公開先が先。private bucket/実Storage/JWT/実無料枠、認証サーバーadapter、権限失効の実Auth/Storage、HEIC等実機。公開URL/直接Storageアクセスは不可 |
| 連絡・チャット | 共通チャット、投票・連絡・通知のβ操作性改善。スコープ別送信・既存履歴保護の隔離候補 | `docs/chat-v1-beta-integration-checklist.md` に従い scoped dispatch と legacy cutover 両方、既存履歴の読み取り保持、旧クライアント送信遮断、個別/グループの権限。実DB/切替は未実施 |
| 日誌/振り返り・その他 | 日誌、過去履歴、共有、担当、期限、出欠等の架空画面と既存SQL回帰 | 実Auth/RLS・権限失効、iPhone/Android実機、スケジューラ、同一ログイン/既存データへの接続。未検証を完成としない |

## 最小の安全な進め方
1. GitHub最新PRと既存統合パッチ・最新β sourceを照合。本人がまとめてGitHub反映を許可した時にのみ競合なしのPRへ反映。公開mainを変更しない。
2. オーナーPCの実バックアップ・隔離復元済み確認（こちらでPCバックアップは行わない）。認証情報込みの復元検証結果が必要、秘密/実生徒データをGit/チャットへ出さない。
3. 対象環境の最新カタログ（実データ行を読まない）と各check SQLを照合。差異を修正・テストし、実運用に必要な新APIの対象と安全な適用順・許可をまとめる。
4. 隔離済みDBの架空アカウントで Auth/REST の正常/負テスト。RLS・ロール/リンク失効・旧クライアント・障害/復元・iPhone/Android画面を検証。公開切替＋DBの変更は明示的な対象環境・承認・復元方法が揃ってから。追加費用0円。実選手データはテストしない。
5. ライブβは安全なUI/架空デモのみ段階反映、未接続機能の有効化は上記条件完了後。1.0の正式サイトは別承認。

## 07:52 JST 追記
β105はノート公開先の架空デモ更新。最新βと月謝＋ランキング＋ノートの合成候補を検証済み。ノート公開先の実ログイン・DB/RLSはまだ未有効。次は画像機能の実ログイン入口を隔離で統合し、認証済みサービス・Storage adapter・権限/容量/失敗処理を実機/実DBの有効化前に確認する。

## 08:22 JST 追記
β106は架空画像デモのみ更新。strict-modeと認証付きHTTP境界を実ローカル通信・架空Auth/REST/Storageで検証。実SupabaseのJWT検証/ユーザーRLS/private SQL/Storage通信adapterと無料枠/rate limitの本番確認が残る。β実ログイン画像・ノート公開先は未有効。

## 08:51 JST 追記
画像の実Supabase接続候補（Auth server＋session照合、caller RLS/専用private SQL、Storage非上書きとmetadata版前後照合、JPEG SHA-256）を実装。実PGlite/架空Auth/Storageとの統合試験およびloopback回帰合格。実projectでのcatalog/Storage version/role設定、認証・無料枠/rate limit/ホスト費用・PC復元・承認は必要。β106維持（実環境未接続）。次はチャットの公開先・旧送信遮断と履歴維持を最新βで隔離統合。

## 09:00 JST 追記
β107の実ログインUIを改善（兄弟割コース0件、ランキング絞り込み、ダッシュボード1か所）。既存DBの書き込みなし。候補側には登録画面への導線あり、実βのコース登録API接続は引き続きゲート。最新β107から scripts/prepare_beta107_combined_v1.py で月謝＋ranking＋strict note/loopbackを再現して検証。新規実DB/本番変更は行っていない。

## 09:24 JST 追記
β108は連絡の架空デモだけ公開。実ログインには接続していない。β107月謝・ranking・strict-note/画像の総合隔離候補にscoped chatと旧全体/旧ルームを統合し、送信IDの本人read-only確認、応答喪失の再送制御、7宛先・役割別返信・旧画面の送信/編集停止を実PGliteと架空Auth/RESTで検証。実DBが旧chat RPCを持つか、実Auth/全ロールRLS、旧端末、切替/復元、costとoperator承認は未実証。月謝登録/実画像/ランキング選手公開も未接続。次の優先はユーザーが報告したコース未登録の根本原因に対し、導入前カタログ検証と既存月謝保護、最新版の統合候補の安全な導入チェックをコードで仕上げる。

## 09:45回 追記
月謝の既存API/権限を上書きしない段階導入をコード化。 `scripts/fee_release_catalog_v1.sql`, `scripts/fee_release_plan_v1.mjs`, `tests/reflection-052/fee-release-plan.mjs` と [手順](fee-release-plan-v1.md)。独立PGlite基準の9段階のカタログ、既知途中/済/不一致、8種の危険な変更、直前・直後チェック失敗時ロールバック、既存コースID/請求/割当不変、6段階追加＋親子同期/兄弟割/期限/発行/受領/取消/金額権限と紐付け解除を検証。実際のDBや本番は変更せずβ108維持。実カタログ・同じnative PG・バックアップ/実Auth/REST・承認が必要。

## 09:52 本人再依頼／β109反映
「記録」にチームランキングのひとまとまり（競技記録、練習量・走行距離、歴代記録）を表示。選手公開設定候補を同じグループに配置し、未接続の実βには準備中と明示。旧集計、コーチ以外の閲覧権限、チーム選択、日誌を保持。β専用Supabase project のカタログを読み取り専用で確認：新公開設定2表・公開/非公開RPC6本（public/private計12）・失効処理5トリガー未導入。旧 shared_distance_ranking public/private は authenticated に実行権限あり、匿名にはなし。新方式に切替時にこの旧経路の許可を撤回する必要がある。必要なβ既存列のUUID、数値、日付等の実型は確認済み。バックアップ文書には12/18第8版復元記録があるが、12/24時点で最新データに対応する復元確認は未確認。DBや権限は変更していない。本人のβ接続指示の範囲で、正確な事前ガード・旧経路の制御と隔離試験を続け、直近の復元確認なしに実利用者データに触れる処理を行わない。

## 10:07 本人再依頼／β110反映
集計項目が独自項目未登録の場合に空（iPhoneの「オプションなし」）、集計ボタンが無効で理由表示なしだった。既存の `training_logs.distance_km` を標準集計項目としてコーチ画面へ追加。βの列権限・RLSはread-only確認（anon列権限なし、authenticated必要列selectあり、コーチ管理・日誌同意・withdrawal guard維持）。新規RPCや実データの書込なし。既存コーチ所属を取得前・後に再照合し、日誌を40選手ずつkeyset paginationで取得。6列のみ、期間/選手/拠点/team厳密照合、60,000記録上限/ページ上限で部分表示禁止、失効/通信失敗/別team/UUID順序違反で破棄。閲覧できる日誌のみ、null/0と有効な距離を区別、km小数3桁・同順位、結果なし明示。独自項目はactiveのみ、取得失敗時も走行距離可。ボタン無効理由・3列期間ボタン・iPhone日付フィールド幅/primary表示、自己ベスト・選手日誌・振り返り・管理の見出しを統一。既存カレンダー/帳票/role権限維持。実ログイン入口を架空Auth/RESTで検証（4/45選手、205記録、複数page/chunk、同順位、全拠点/個別、null/0、空項目・通信断・権限失効・他team・空記録）。custom metric 1003人、競技記録1003人、隔離の公開設定3指標回帰合格。β110は既存DBのread-only操作だけ、選手公開設定の新権限/RPCは未接続。実Auth/実端末/実日誌のテストは未実施。

## 10:16 本人依頼／β111反映・ランキング新権限の導入ゲート
選手選択欄を削除し、練習量ランキングの展開と「今週」「今月」「今年」で全在籍選手を自動集計。更新で選手一覧を再取得。旧custom RPCは100人ずつ安全に分割して全体dense rank、 native距離は40人ずつ既存RLS、選択上限1000を廃止し全件取得できない場合はランキング非表示。初期全員、45人距離のpage/chunk・拠点・失効・空・途中障害・選手増減＋1,003人custom11バッチの全体同順位、非コーチ隔離、候補の公開設定回帰を架空Auth/RESTで確認。β111の実公開済み。本人へ10:19報告。
別途、選手公開設定の `ranking_release_catalog_v1.sql`, `ranking_release_plan_v1.mjs`, `ranking-release-plan.mjs` を追加。実βの234構成・既存旧API2、新API0をread-only照合（MD5 dca1d3e213d1ebb47f19668da3a33a4b、固定search_path）。独立PGliteで8種のcatalog変化、導入前後の不一致rollback、旧設定/日誌等既存表保存、旧権限のみ撤回、既存コーチ集計継続・選手初期非公開を検証。実native PG、最新のPCバックアップ復元、実Auth/REST接続を確認する前には実DB変更しない。詳細 `docs/ranking-release-plan-v1.md`。

## 10:45回 追記
実native PostgreSQL 17.12の独立2クラスタをネット接続なしで再構築。ランキング導入候補の前後完全一致、前/後の権限差注入rollback、10表既存データ保全、旧API拒否、コーチ全体・拠点ランキング、選手/親/匿名/別team/親再リンク・同順位を新規native試験で確認。repo再構築232構成に対し実β234構成、live-only日誌同意guard/policy各1、共通20構成差。実βの保護を上書きしないため適用不可。独立した最新schema/復元、実Auth/RESTの確認は残る。β111維持、実DB/本番/GitHub書込なし。詳細は `docs/ranking-release-plan-v1.md`。

## 11:15回 追記
ランキング公開・非公開の実ログイン入口を最新β111隔離合成から実候補SQLに結合。架空Authと標準入力の固定SQL bridge（実PGlite）でコーチ設定、応答喪失、選手3指標/4人・親本人同意/兄弟切替、非公開時結果消去、匿名/他team/親のランキング拒否、日誌共有とランキング同意を分離したRLSを新規確認。実βの既存日誌保護を参考にした独立架空fixtureであり、本番カタログの独立参照とはしない。最新schema/PC復元が未確認のため実DB・βログイン機能の変更なし、β111維持。

## 11:24–11:34 本人再指示／ランキング実β112反映
独立repo schemaとレビュー済みprovider/日誌guard/権限の差分をreplayし実β234構成に完全一致。nativeのatomic guard、実PostgREST JWTの明示RPC権限、PGlite RLSと実画面の試験合格。native runnerのRLS自体は空sentinelでも拒否されない異常を確認し証明扱いせず、実βのread-only RLS active確認と**同一atomic transaction内の実ロール・RLS・架空非所属/匿名拒否・新2表空のsentinel**で全検証成功時のみ適用。既存行の変更・削除なし、旧rankingのauthenticated EXECUTEだけ撤回、初期非公開。実β後278構成 3d5de5846148fbbb743c320914416c28 完全一致、実匿名REST 401。実β112の記録→チームランキング→選手へのランキング公開設定を公開、既存全員集計を維持。実利用者でのログイン/実機確認未実施。通常公開/本番DB・料金・他機能変更なし。PC完全バックアップ最新版は未確認であり、こちらでは作らず非破壊の限定DDLで進めた。詳細 `docs/ranking-release-plan-v1.md`。

## 11:45回／11:55 β113実月謝機能接続
実β既存3段階の205構成と独立native参照完全一致。既存権限・月謝通知は保護者限定の現live仕様を維持、nativeの6段階guardと既存架空行保全、PGlite月謝/RLS/親子/既存請求保護を新規確認。実β専用DBに stage4–9 を各atomic before/after＋実role RLS active/非所属/匿名拒否条件で適用し、全6段階SUCCESS・最終216構成 16c3f1384a5c48f080741a8faadb69a4。実価格/割当/発行/受領行は変更せず、本番/通常公開/費用変更なし。β113公開成功。管理→月謝管理・兄弟割、コース/選手設定/価格/期限/兄弟割/確認、親子同期。最新実画面の架空7操作合格、HTTP200/footer113・SW/fee/rank module一致、実匿名REST401。実利用者ログイン/実機、実請求・支払い操作は未検証。本人へ通知済。適用済SQL再実行不可。PR #113に検証コードと証跡を引継ぐ。

## 12:15回　予定→記録の日誌履歴を再取得
PR #113 1bbc4c3の11 workflow中9成功、Reflection browserとDiary real Auth browserの2失敗。履歴fixtureに実APIと同じ team_id/athlete_id、日付/ID降順、変更対象IDの照合を追加。実Authで予定から日誌作成後に記録へ戻ると、hidden中に開いたdetailsには再度toggleが発火せず履歴が空になる問題を確認。表示切替時に開いた本人日誌だけ再取得する修正。家族の閲覧と未保存編集の保持・スコープ/403/503拒否・既存データ維持を変更しない。架空Chromiumで65件の履歴/記録移動、旧体調/練習前疲労度、旧日誌の編集・取消、親兄弟切替を確認。実β113から限定変更を再現するscripts/activate_beta114_diary_history_v1.py（index/swのみ）とdocs/beta114-diary-history-fix-v1.patch。実Auth/WebKit CIの再確認は新headを待つ。DB、費用、実選手データに変更なし。

## 12:45回　月謝コースの追加・変更を兄弟割へ即時反映
前head ee3642c : 8/11 CI 成功、日誌labels Android/WebKitとも合格。残件はReflection browserの旧選択解除ボタン（表示される「全員の選択を解除」で同じ回帰を継続）、実Authブラウザの大会分離後の旧月間grid操作（独立大会予定の詳細に変更、目標記録も確認）、配信物更新後のroot SWキャッシュ版（98）を修正。旧週設定fixtureのage_bandが未導入で400となる場合は旧環境fallbackを維持。実Auth再確認は新head CIで行う。
コーチの月謝コース追加・価格変更時に兄弟割のコース・選手一覧を自動更新。同じrevisionの場合は入力中のコース選択・割引額・有効設定・選手組合せを保持して見積だけ再計算。通信失敗・別コーチ更新は保存を停止し、再取得または本人の明示的な未保存破棄を案内。保存結果の確認待ち中は一覧の自動表示更新を遅延。新規請求や月謝コースの実データを一切作成せず、合成Auth/RESTで初めてのコース追加、2件目追加、月額変更、失敗復帰、revision差、ログアウト後の遅延を検証。300px台の狭幅。実β114からindex/SW/fee module2のみ更新するガード scripts/activate_beta115_fee_catalog_v1.py と docs/beta115-fee-catalog-v1.patch。実βのランキング・月謝APIは変更なし。本番DB/通常公開/実データ/費用変更なし。

## 12:58・本人の依頼／13:02 β116 ノート公開先実接続
本人「ノートに画像はまだ貼れない？ 選手、保護者には別に書きたい」。公開先分離のみ実接続。実β115ノートのRLS・既存列権限・既存2trigger・関連membership/athletes/parent_links・role/Auth catalog 101構成 92eb6b99a87d8867b06afa3701ec6f98、独立native PG17.12 repo replay+レビュー済みprovider service_role権限補完と全101 component digest完全一致。独立2クラスタbefore/after、guard前後の不一致rollback、PGlite旧ノートID/revision/timestamp保存、選手/保護者分離、兼任、他team/解除/退会/匿名、既存permissive追加時のrestrictive、版/取り下げ/trigger無効の拒否に合格。native single-user RLSは証明しない。実β限定 team_note_audience_v1_guarded_beta **適用済み、再実行禁止**。SQL SHA256 fd78d05662260ffe50f109b6b8a0d22c83a38ce69e107acbbe914b316a5dc534、atomic before/after＋実role RLS active、架空非所属SELECT空、anon readiness/SELECT拒否、旧ノートはすべて共通の初期値チェック。既存行書換・実ノート作成なし。事後105構成 44f069e7caae52c05f8a1cdf72e15415 独立nativeと実完全一致。実匿名REST read/probe 401。実β116 source 3f5cda074fcfc53ccb2d21364f766c67014be1e5、version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_997d21fabcac8191aebf8e43e970ffd3、deploy appgdep_6b2c994d0da0819196e9a84740bf4be4 成功。index/SW/team-notes-052.jsのみ限定更新、requireAudience:trueで旧schema fallbackなし。実β候補で架空 coach 105/選手親70件、公開先必須、独立公開/共通、権限と不正応答、書込結果確認・遅延、月謝コース追加更新・ranking3ロール成功。HTTP200/footer116、SW/notes/fee/ranking modules完全一致。画像サービスは未接続・私有Storage bucket未作成（既存の対象2名bucketなし）、デモ・HTTP server候補あり。画像は実Supabase storage/error/authの無料枠/安全なホスト/強制quota確認を別途継続する。実利用者ログインと実機・PC最新バックアップ未確認。実価格/請求/本番DB/通常公開/費用未変更。本人13:02報告。

## 13:15回／13:23 β117 ノート画像実接続
本人の未完了依頼（ノート画像）を実接続。SAKURA ONE Supabase組織をget_organizationでFree（tier_free）確認。β116のStorage buckets/objects 0、画像/関連public tables・private/role/Auth・必要provider metadataを独立native PG17.12再現し121構成 598d462c240bf13c9e101df9731d946b 全component一致。新stage194 0b486c9f0008e081d9f9a56f2790fec0、2クラスタ前後差rollback確認。実β限定 note_image_disabled_guarded_beta **成功済み再実行禁止** SQL SHA 71642a83360990114995a009ca8ca8e44ae6fa48ab84306b693bcb7fe90a3665。私有bucket JPEGのみ1MiB、browser direct 4操作restrictive拒否・画像readyのみ列RLS・private worker/固定service-only RPC・初期OFF。実RLS activeと架空非所属/anon/禁制列/disabled API拒否、事後194実完全一致。
Edge Function note-images-v1（id adae5200-626e-4457-b089-4a18296e9b7d、version1、verify_jwt=true、sha36af422c36cb42f47a93c1c1ec8a5ab1b371030f2313af5e332e1953927f1f2c）実βのみ。固定βOrigin CORS、標準server secretはruntimeのみ・非表示、Auth server+session再確認、caller RLS、実provider bucket private/JPEG/1MiB API事前確認、再JPEG/immutable version・SHA256 readback・失効再確認、rate limit DB月5000操作/100 upload/500 download・actor日120/10/60、既存Storage利用不明時停止・総100MiB/チーム25MiB/ノート3枚。実preflight良204・別Origin403・JWTなし401・anon403。隔離PGlite/Edge CORS mock/auth/storage、初期OFF、サービス権限、quota、JPEG再圧縮、公開先/リンク/セッション失効、改変画像拒否、取消、通信切れの自動再送なし。既存6 note-image suiteと新Edge試験合格。実β117同一パッケージの320px125% Chromium実入口で合成画像2回（1回ACK喪失/再取得）・coach/親/選手の範囲・logout/strict拒否、月謝/ランキング回帰合格。実β note_image_enable_guarded_beta（SHA435fdc3782fd296ce9072fed9e4033a50fa93584b46b5a8d976eb6027bcaf602）**成功済み再実行禁止**。194 fingerprint一致・実bucket確認・架空非所属ready/rate/無session/予約拒否、gate=trueのみ、実画像/Storage objects/カウンター0。実端末・実利用者での初回画像保存/取得・iPhone HEIC native decodeは未検証、Storage実書き込みのバージョン/ハッシュは初回の実ユーザー操作で厳密に検査される。
実β117 source f9828c6cb108ffc8bc1193c810058d7641c07b05 version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_2c47b34278048191ae0757cb733becb0 deploy appgdep_6b2c9e16318081919296b761e8d63f8a succeeded。index/SW/画像2 moduleのみ、旧notes/fee/rank保持。連絡→ノート掲載→画像を表示→画像選択→この画像を追加。追加費用なし、通常公開/本番DB/実ユーザー・実ノート・実画像変更なし。実利用者操作による画像の登録は本人に任せる。前PR CIの実Auth home初期順序後の旧first selectorを明示ボタンへ、contact demoのprivate_replyを実契約coach_replyに修正（Chromium demo全件合格）。新CIで再確認。

## 13:45回　β118 ノート画像の導線と本文の独立表示
実β117の画像state集計は0件（本人の実画像登録は未確認；実画像を登録したり個人内容を読んだりしない）。既存β117の画像API・Storage・gate・schemaの変更なし。画像サービスの応答待ちや通信障害が本文閲覧をブロックしないよう、ノート一覧と画像のreadinessを非同期分離。選手/保護者/共通のRLSとstrict capabilityはそのまま、view/session失効時の遅延応答は破棄、画像APIタイムアウトを追加。コーチの画像ボタン「画像を追加・確認」、掲載前の説明、掲載確定後にそのノートへ移動してタイトルをフォーカス（フィルターによる新規ノートの非表示を避け、確認不能時は再送しない）。画像自動送信なし。旧画像・本文は既存の権限を維持。ホームの自己ベスト等のボタンに明示的accessible nameを設定し、見た目の矢印が名称に混ざる問題を修正。前PR CIは10/11合格、Diary real Auth browserの旧exact nameは上記修正で解消を確認、実CI再試験。架空実β118画面：held readiness中に本文表示、掲載/フィルター/タイトルfocus、role/session/logout stale、画像2件と応答不明のreadback、公開先3役割、50/70/105件ページング・更新/取消・権限失効、home3役割正確名で自己ベスト、月謝コース更新の回帰。Root home3役割も合格。script activate_beta118_note_guide_v1.pyとβ118限定差分、旧世代再現は前commit/前実ソース厳守。本番・DB・画像・費用変更なし。

## 14:15回　β119 選手・保護者チャットの実β接続（段階移行）
実β118 metadataだけ確認。旧scope API/2 private tables/旧全体chat/guard導入済み、receiptだけ欠落、operator setterはreceipt条件追加前だった。実before 199構成 5778b378c3cdc704c56d818e19e1144e、独立native PG17.12で旧候補を再現して全199component一致。新候補200構成 68339515d7cef68f72ea260d74b7a312、独立native 2クラスタ前後差 rollback。実β限定 chat_receipt_guarded_beta **成功済み再実行禁止**、実の事後digest完全一致。既存scoped 0、旧全体1、cutover 0（件数のみ、内容・ID未読）のまま。get_chat_dispatch_receipt_v1とoperator-only setterの前提確認のみ差替、実メッセージ/宛先/チーム設定を一切変更していない。実RLS active/架空非所属inbox空とreceipt/preview/archive拒否・anon拒否・browser切替不可を同一transactionで検証。通常公開/本番DB/費用は未変更。
β118の実ソースから4ファイルだけ更新。固定βOrigin+backendのみlive scoped module、旧全体chatは新clientで履歴のみ・既存の取り下げ可、旧送信APIのチーム単位サーバー停止はまだ実行していない（旧クライアントの切替と実利用者の受送信を確認してから）。コーチ7宛先、選手と保護者の区別、コーチへの個別返信、同役割グループ返信opt-in、確認した宛先が変われば送信拒否、ACK喪失のread-only receipt、別チーム/ログアウト/失効時の消去。選手/保護者に自由な同役割個別送信UIなし。個別連絡は現行チーム設定に従う。no fallback to mixed sender、新API取得不可時は読み直し案内、送信と更新timeout。
隔離35 PostgreSQL scenariosとlegacy room RLS/guard/rollback、従来rehearsal Chromium、β119 exact候補320px125% Chromiumの3役割/7宛先/宛先変更/receipt/履歴30件+続き/不正page/権限拒否/ログアウト/以前の旧全体履歴の保護を検証。ノート画像3役割（本文独立・実HTTP合成画像・失敗回復）と月謝コースの回帰合格。実ユーザーでの初回送受信・実iPhone・PC最新バックアップは未確認。以前の実データとβ118各APIをそのまま維持。前CI 10/11成功、Diary real Auth browserが管理へ統合済みdashboardを記録から開こうとした失敗を、coach管理で同一相談/日誌feedbackを検査し記録にはないこともassertに修正。staff-onlyは記録を維持。再CI確認。

### β120: Team individual-contact setting (2026-12-24)

- Existing beta `public.teams.direct_chat_enabled` column is readable and writable by authenticated users subject to RLS; read policy is `is_team_member(id)`, update USING and WITH CHECK are both `is_team_coach(id)`. Actual beta read-only catalog verified RLS active, 3 teams / 0 enabled; no real team settings changed.
- Exact beta119 overlay `scripts/activate_beta120_chat_settings_v1.py` updates index, cache key and the new `chat-scoped-settings-v1.mjs` only; preserves notes/images/fees/ranking and the former scoped module. Coach chooses ON/OFF and explicitly saves. PATCH uses exact team, expected old boolean, only the setting column, return representation, then independently GETs exact team/state. No automatic writes/retries. Conflict leaves chosen value; unknown result blocks save until a read-only check. Coach-only server RLS unchanged. Private options disabled while OFF or unknown; parent/athlete read-only guidance. Group replies are separate and require the coach to allow the discussion; team-wide send is unchanged. Existing pending dispatch receipts remain checked independently.
- Synthetic exact HTTPS candidate: 320px / 125% Chromium, all seven scopes, separate team and roles, OFF no private reply, independent group reply, explicit save, compare-and-set conflict/forbidden, lost ACK/readback, no duplicate setting write, legacy history, message ACK recovery and role logout. Exact candidate diary calendar (including parent shared/unshared/health permission and revoked sharing), fee catalog refresh and note/image regressions passed. Real account and physical iPhone remain unverified; no actual messages/notes/images/bills created. No production or database migration.
- Diary real Auth browser previous failure: general-release/loopback parent calendar deliberately fails closed pending verified beta consent policy. The real-Auth test now asserts absence of calendar details/markers for that environment; separate beta calendar fixture asserts all authorized detail, two sessions, consent and revocation. Existing parent diary records/attendance tests unchanged.

### β121: fifteen images per note (owner request 15:02 JST)

- Maximum 15 pending/ready images per note. Existing server-side 1MiB per normalized JPEG, 25MiB/team and 100MiB note-project quota, bucket privacy, cross-team and audience RLS, session check, immutable object version/hash, withheld/withdrawn quota, and global monthly 100 uploads / 500 downloads / 5,000 requests are unchanged. Actor daily upload cap 10→20, not unlimited; 120 requests / 60 downloads per actor/day unchanged. No paid plan. Client seeks <=512KiB with existing 1MiB maximum, sequential compression, JPEG pixel re-encode; multiple files are prepared before confirmation. After first uncertain upload stop, read back confirmed IDs and report uncertain/unsent, no automatic resend. Gallery loads first five then five more on demand to minimize bandwidth. Existing single image, withdrawal, note audience and identity handling retained.
- Independent native exact pre 194:0b486c9f0008e081d9f9a56f2790fec0 → post 194:2a3050dda23200140739368d8243180e; both drift rollbacks. Only three function bodies changed (`reserve_note_image_v1`, `note_image_capacity_v1`, `note_image_edge_rate_v1`), no ACL/table/object changes. SQL `drafts/note_image_15_guarded_beta_20261224.sql`; guard rechecks actual catalog and negative role sentinel. Existing Edge version 1 exact checked against archived package; version 2 candidate changes only service/list bound and REST adapter page bound. JWT verification unchanged.
- Synthetic Edge/PGlite 15 uploads, distinct IDs, 16th rejected, 15 parent reads, denied athlete/other-team, immutable hash, session/audience revocation, request limits and withdrawal. Exact beta candidate at 320px/125%: 16 selection rejected, 2 selected then lost ACK first stops, 14 selected and saved, 15 shown in 5/10/15 pages, no duplicate upload, role scope and revoked fetch, previous single image/readiness/notes/parent tests. No actual notes/images created. Physical iPhone and first real account upload remain unverified. User may select multiple photos; keep page open during sequential upload.

### β122: in-app unread chat state and contact badge

- Separate from legacy notifications and external push: use existing scoped send-time recipient snapshots, add private nullable `read_at` and partial index. Count/mark only currently eligible incoming, non-withdrawn recipient messages, same role/campus/parent-link rule as the inbox; exclude sender, other team, new joiners, unrelated roles. No content/names copied to notice or push queues; no automatic sends. Three authenticated RPCs return bounded count and requested visible/unread IDs only, never other recipient identities. Private helper has no browser grant. Explicit per-message or current 30-message page read action, compare exact readback (visible IDs distinguish revoked visibility), no automatic retry, idempotent timestamps and single-statement all-visible conditional write. Existing send/read-only legacy guard remains; no old-client cutover.
- Exact native chat catalog 200:68339515d7cef68f72ea260d74b7a312 → 206:a7a67cd8843b9dba629485ea067d0532, two independent clusters and before/after drift rollback. Actual prior aggregate scoped0/legacy1/cutover0. SQL guard checks exact catalog, actual RLS and nonmember/anonymous sentinels, no live messages/read receipts created.
- Synthetic PGlite 35 scenarios incl seven scopes, parent/athlete/coach visibility, sender exclusion, no partial stale batch, idempotence, other team, revoked membership, new joiner, withdrawn group, independent read states. Exact beta122 Chromium 320px125% contact nav badge, home entry, page/per-message explicit read, lost ACK + readback recovery, independent roles, previous chat behavior. Image 15/audience, fees and calendar regressions. Actual first message/read receipt, physical phone and external push are not yet verified. CI real Auth browser fixture now uses the synthetic key required by the existing guard (loopback origin and explicitly intercepted REST); no widening of live guard; receipt endpoint added to the isolated allowlist.
