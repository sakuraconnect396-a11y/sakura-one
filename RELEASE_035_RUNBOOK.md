# SAKURA ONE 0.35 本番移行手順（公開前レビュー用）
対象 PR #36。移行時は対象コミットの CI 7/7 を確認する。隔離環境では架空データと本番から照合したスキーマ情報を用いる。

## Gate A: 移行前
- 本番の現行バージョン、main、PR差分、移行履歴を再確認する。
- 本番のスキーマ、列権限、RLS、関数・トリガー、依存関係、Data API公開スキーマを照合する。秘密情報・実在選手のデータはgitやCIへ入れない。
- 既存の9主要テーブルでRLS有効、training_logs.distance_km既存、team_membersの主キーは(team_id,user_id,role)を確認済み。全依存関係の照合は未完了。
- 所有者が管理する安全なバックアップと復元方法を確認し、隔離環境で復旧を検証する。無料プランで復元可能とは仮定しない。
- 匿名設定の選手は共有ランキングから除外する。現行の共有表示は、現役選手が明示的に同意した実名データに限定し、公開前に権限・同意条件を再確認する。
- 本番変更・公開の明示承認を得る。費用が生じる操作は禁止。

## Gate B: 移行順序
既存移行履歴と照合し、未適用のものだけをレビューしたバージョン管理済み移行として実行する。下記はCIの依存順序であり、本番に直接貼り付ける手順ではない。
1. supabase/migrations/20261211 の001〜009
2. drafts/training_diary_scores.sql
3. drafts/athlete_competition_category.sql
4. drafts/team_locations.sql
5. drafts/training_diary_venue.sql
6. drafts/training_ranking_preferences.sql
7. drafts/shared_distance_ranking.sql（プライバシー審査通過時のみ）
8. drafts/makeup_requests_schema.sql
9. drafts/makeup_request_submit.sql
10. drafts/makeup_request_decide.sql
11. drafts/training_log_corrections.sql
12. drafts/protect_historical_competition_rankings.sql
13. drafts/parent_withdrawn_records.sql

全入力が未適用であることを照合したうえで、対象コミットから `python3 tests/build_release_035_sql.py > release-035.sql` でレビュー対象の SQL を生成する。入力の適用状況に差があれば手順を止めて対象を再レビューする。所有者の承認後に限り、管理接続から `psql -X -v ON_ERROR_STOP=1 -f release-035.sql` で実行する。生成ファイルは単一トランザクションで、ロック待ちは5秒で失敗する。既存データの削除、拠点の推測による補完は禁止。適用後に列、関数、権限、RLS、アドバイザーを確認。旧0.34クライアントが移行後も動くことを検証する（特にコーチ直接編集制限）。

## Gate C: 公開
- 0.35のindex表示とサービスワーカーキャッシュを同時に更新する。
- 新規コミットについて全7 CIを確認し、承認後のみmainに統合する。
- GitHub Pages配信完了と公開ファイルのバージョンを確認する。
- iPhone相当の画面でログイン・ログアウト、コーチ/選手/保護者の権限、距離/拠点保存、ランキング同意、振替、PWA更新を検証する。実在選手のデータはテストに使わない。

## 障害時
- DB適用前: 中止してPRを修正する。
- DB適用失敗: トランザクションのロールバックを確認し、部分適用なら追加変更を止め、移行履歴と実スキーマを照合する。
- 公開後: レビュー済み旧フロントへの復帰を検討する。ただし旧クライアントと新DBの互換性を先に確認する。
- 新しい記録が保存された後にテーブルや列をDROPすることは禁止。原則としてデータを保持した前進修正を行う。バックアップからの復元は保存済み新規データへの影響を確認し、所有者承認を得てから行う。
- 復旧演習・本番互換性・最終承認が揃うまでは公開不可。

所有者報告では、本番バックアップ取得とアーカイブの読み取り検査（終了コード0）が完了。本番バックアップの復元は未検証。隔離環境では架空の既存日誌を含むバックアップの復元、移行末尾での障害時の全体ロールバック、移行後の既存日誌の一致を検証する。本番移行と正式公開は承認待ち。

## Owner pricing policy (deferred until after 0.35)
SAKURA GROW UP active athletes and guardians use team features free of charge, without paid feature restrictions. Verified graduates retain lifetime free individual features, not access to private team records. Other clubs and general runners may have separate future plans. No billing implementation or paid infrastructure in 0.35; entitlements must eventually be enforced server-side, not by club display name or client flags.
