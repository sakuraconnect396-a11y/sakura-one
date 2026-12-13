# 0.52 DB統合手順（隔離環境限定）
前提：0.50までの依存スキーマを確認する。本番適用禁止。0.51のGPS機器で記録した練習の取り込みは中優先度で、0.52の確認版の前提ではない。スマホ本体でのGPS計測は対象外。
## SQL適用候補順
1. reflection_storage_052.sql
2. reflection_read_052.sql
3. reflection_sharing_052.sql
4. reflection_revision_052.sql
5. reflection_validation_052.sql
6. reflection_summary_settings_052.sql
7. reflection_write_internal_052.sql
8. reflection_parent_consent_052.sql
9. reflection_privacy_052.sql
10. reflection_feedback_052.sql
11. reflection_read_rpc_052.sql
12. reflection_application_052.sql（検証済みの入口だけを認証済みロールに公開）
13. reflection_live_summary_052.sql（本人の期間内集計のみ）
14. reflection_deadlines_052.sql（提出ありの期限と任意の未提出通知）
15. reflection_assignments_052.sql（チーム別に明示委任する担当コーチ管理）
## 開発版の統合と検証
- 本体の「記録」タブに、選手の下書き・提出・共有設定、保護者の共有済み閲覧、コーチの設定と担当選手の提出状況・履歴を接続。チームは種類ごとに「提出あり」「メモのみ（提出なし）」を選択できる。メモは保存後も本人が編集でき、担当コーチは閲覧可能。メモは保護者共有・提出状況には含めず、過去の記録は作成時の設定を保持する。別ページのデモは引き続き実DBに接続しない。
- 保護者認可は選手本人の期間別設定のみ。旧 `parent_shared` 列は互換性のため残すが権限には使用しない。履歴のテンプレートは提出時のバージョンのまま保持する。
- 自動集計は選手本人の画面にのみ表示。チームが種類別に選んだ項目だけを返す。休養日は除外し、未記録の距離・時間は0と区別する。自己ベストは公式・承認済みの種目/単位別に、同日最良が過去記録を更新した回数（初記録は除外）。
- 締切は日本時間の日付（当日中）。翌日以降、通知を明示的に有効化した対象に、まだ提出していない在籍選手だけ1回通知する。後からの提出を妨げない。通知にメモ本文・氏名・締切対象名は載せない。開発SQLはスケジュールを登録しない。配信確認後の運用例（本番承認後のみ）：朝9時JSTにDB管理ロールで `select private.generate_reflection_reminders_052();` を実行。
- 担当コーチの割当は「記録 → 振り返り」から、DB管理者が明示的に委任した在籍コーチのみ管理できる。委任には `private.reflection_assignment_managers_052(team_id,user_id)` を使用し、一般コーチが変更できる0.40スタッフ権限とは分離する。担当に追加すると履歴を閲覧でき、外すと再取得できなくなる。管理権限だけでは履歴を閲覧できない。候補にメールアドレスは出さず、登録済みの表示名とID末尾で識別する。本番での初回委任と通知ジョブ有効化は別途承認が必要。
- `npm ci --prefix tests/reflection-052 --ignore-scripts` → `npm test --prefix tests/reflection-052` で、既存カタログを再現した隔離PostgreSQL（PGlite）にSQLを適用し、ロール別の読書き・共有解除・バックアップ復元を検証できる。
- `node tests/reflection-052/browser.mjs` は架空REST応答を使うブラウザ確認。iPhone/Android相当を確認するが、実機・Supabase Auth/REST検証とは区別する。
- `SAKURA_TEST_AUTH_BROWSER=1 bash tests/run_diary_local_auth.sh` で、既存の隔離GoTrue・PostgREST環境を使い、別アカウントで振り返りAPIの権限を確認できる。実機や本番認証には接続しない。
- この段階で本番適用・配信設定変更は行わない。

## リリース条件
- 架空データのみの隔離DBで全SQLを実行し、構文・依存関係を検証。
- 選手本人、担当コーチ、未担当コーチ、別チーム、未ログイン、紐付け済み保護者、解除後の保護者を検証。
- 同時更新、重複作成、設定履歴、同意撤回、イベント対象者を検証。
- 4種類それぞれの初期非公開、提出前非公開、過去提出への遡及共有、OFF直後の遮断、紐付け解除、所属解除、代理設定拒否を検証。直接SELECTと履歴RPCの双方で確認。
- `bash tests/run_release_recovery_040.sh catalog` で PostgreSQL 17 の `pg_dump` から別クラスタへ復元し、0.52の記録・共有・担当・期限・通知の重複防止に加え、旧版のデータ・健康・所属・チーム運営の権限が保たれることを確認（架空データのみ）。
- 試験用と公開用で接続先が別であることを確認し、確認版で管理コーチ・選手・保護者をそれぞれ試す。実端末の確認、配布先の承認、本番適用は自動テストと区別する。
- JavaScriptテスト合格だけではDBの合格とみなさない。
