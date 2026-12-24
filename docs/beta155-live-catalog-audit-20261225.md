# β155 実β接続・権限の読取点検（2026-12-25 朝 JST）
対象：既存β専用Supabase（sakura-one-beta）。**通常本番・実βへの書込、migration再適用、実送信、秘密値/鍵、実個人行の取得なし。** カタログ、関数ハッシュ、許可設定と非識別集計のみ。直前の[β155配信物28試験＋WebKit補助3スイート](./beta155-release-readiness-20261225.md)とは別の実環境メタデータ点検。本人6:10の進捗問い合わせにβ155までの完了を案内済。

## 現在確認できた実環境
- Project ACTIVE_HEALTHY、Postgres 17.12、組織 Free。migration履歴34件の最後は `reviewed_exit_guarded_beta_20261224` (20261224145503)。直前の適用済みranking・fee stage4–9・note audience/enable/15・chat receipt/unread・diary comment・push sender・historical/default ON・former read/exitも履歴あり。再適用不要・禁止。
- JWT検証ONのEdge 3本がACTIVE：note-images-v1 v2、chat-push-v1 v4、chat-push-sender-v1 v1。note v2 bundle digest `74c9b63d4fbb56cee74183b8b3fe0e26e10496414b0d5234c5f55f53b2668dfc`、chat-push v4 `8fd3aa5735c126c9c00c984d4d8599fb46aef3fc0964435176e7f9a8a88ef7bd`、sender v1 `698a9c3bf833919e5666ea1f2c8a510a23800122da5dde27e04c8c4ae05b4f81`。後者2件は以前の記録とも一致。Edge本体や環境変数は取得していない。
- 最新退出・歴代・関連招待カタログを既存 `scripts/reviewed_exit_release_catalog_v1.sql` の読取fingerprint（read-only transaction、pg_catalog/public search_path）で再取得し、**371:30da79c1292ff48991ebb5f1d2350668 が最後の実β適用後と完全一致**。
- 同じ読取方法で現在の他機能fingerprintを記録：chat sender 309:3e9a07c0014657217a0b45b7c453a811、画像 203:4e58d699dfac942cdcf771182c1288d6、fee 221:0bd8ce71fcb0ad8412ca573d6a05dd4d、ranking 289:e982d47dca28c8a8d9772b442971e252、chat 230:44513b1b835c5d0860f6b0b3c6d8365a。旧版のfingerprint対象には後続の関数/trigger/関連テーブルも含まれるので当時の値との違いを独立した異常/適用指示とは扱わない。今回の現況基準値であり独立環境再現確認は別。

## 役割・画像の重要な境界
- public 63/63 tables RLS ON、private 29/29 RLS ON、storage 10/10 RLS ON。public/privateのanon直接表・列アクセス0、privateのauthenticated直接表・列アクセス0。publicのauthenticated可読ビュー0。team_invites/ランキング設定・同意・兄弟割設定/発行receiptに一般ユーザーの直接表・列権限なし。
- 月謝RLSはコーチまたは紐付いた保護者、その選手の請求・コース/期限を許可。選手金額を許可しない。保護者リンクは本人またはコーチ、拠点・名簿は本人/該当保護者/コーチという既存条件を確認。月謝・ノート画像・親紐付けは列単位grantなので表全体grantの有無だけで判断しない。月謝の直接INSERT/UPDATEなし、既存RPC経由。
- Ranking/fee/note/push/chat/歴代/退出系のpublic関数59・private関数62についてanon実行0、公開側authenticated 45、private側authenticated実行grantは18（private内のテーブルへの直接権限0、個々のRPC権限やData API公開schemaは別途確認）。旧shared_distance_rankingは一般権限なし。note画像dispatch/rate、通知sender bootstrapはservice限定。legacyチャット切替setterはoperator限定で一般権限なし。
- ノート公開先・画像read guard・日誌保護者共有/撤回はRESTRICTIVE policy。画像は `sakura-note-images-v1` private bucket のみ（JPEG 1MiB制限、他bucketなし）、Storage objectsの直接read/add/update/deleteを全4 restrictive guardで禁止。画像metadataの読み取り可能列はid/team/note/size/created_atでStorage path不可、DB関数の15枚上限・20枚/日とglobal5000 requestsの参照を確認。個別画像/実ユーザーのアップロード・配信を行った意味ではない。
- **アルバム用bucketも公開クラウド導線も未接続**。過去のalbum migration名だけでは利用可能と判断しない。既存[album integration gates](./album-beta-integration-v1.md)を守る。

## 通知・旧チャット実運用gate
非識別集計のみ：push config enabled=true、sender enabled=true、未期限の有効端末1、sender run 0。所有者の通知ON報告と整合するが、実際の閉アプリ通知配信記録はまだない。実生徒へ試験送信せず、所有者の指定する安全な試験先で実受信を確認する。
旧チャットのサーバー側read-only切替チーム数0。新β画面は旧履歴を表示し、旧送信を使わない。旧端末モードのサーバー側切替は、既存記録を保持したまま安全な実機確認と手順を完了した後の別操作。anon公開の体験フォーム用有効リンク数0。

## アドバイザーの判定
- Security: RLS no-policy INFO 34件（private29/public3/兄弟割schema2）。すべて一般の直接アクセスを閉じた表と確認済。機械的に許可ポリシーを追加しない。
- WARN: anon SECURITY DEFINER 1（体験申込 `submit_club_trial_042` の意図された公開フォーム用）、authenticated SECURITY DEFINER 64、漏洩パスワード照合1。public 78/private 77 definer中、search_path未固定は0。体験受付のrepo実装は期限付きUUID・上限100・行ロック・入力検証・既存メール重複防止・クラブ種類で限定。現行関数も期限/ロック/枠/検証/クラブguard参照あり、有効リンク0。直接実行・実入力テストなし。definer警告の数だけで脆弱性・件数を断定せず、役割/RPCの隔離負試験を優先する。
- 漏洩パスワード照合は[公式ガイド](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection)でPro以上限定。無料方針なので未変更、合理的なパスワード強度/使い回し防止/所有者MFAを優先し、課金はしない。
- Performance: unindexed foreign keys INFO50、auth RLS initplan WARN41、unused indexes INFO17、multiple permissive policies WARN27。これは大規模時の候補であり現在の実測遅延/漏洩ではない。コーチ・保護者で異なるRLSを単に一緒にしない。少数チームの未使用indexを削除せず、1000名超・長期日誌など架空データの隔離EXPLAINで効果が大きい箇所を特定してから、安全な候補を作る。
- [Supabase公式database linter](https://supabase.com/docs/guides/database/database-linter) / [RLSの性能改善ガイド](https://supabase.com/docs/guides/database/postgres/row-level-security)参照。

再確認：`scripts/check_beta155_live_catalog_readonly.sql` は読取専用transaction、非識別の設定/集計のみ。β専用project以外では実行しない。今回は変更なしなので新β公開なし。PR #113の前head 5756935 のCI12/12成功。次は大規模運用に向け既存RLS/クエリの架空ベンチマークと安全なチューニング候補を準備する。本番や実βの設定・実データ変更は行わない。
