# 0.52 DB統合手順（隔離環境限定）
前提：0.50までの依存スキーマを確認し、0.51との競合を確認する。本番適用禁止。
## SQL適用候補順
1. reflection_storage_052.sql
2. reflection_read_052.sql
3. reflection_sharing_052.sql
4. reflection_revision_052.sql
5. reflection_validation_052.sql
6. reflection_summary_settings_052.sql
7. reflection_write_internal_052.sql
8. reflection_parent_consent_052.sql
9. reflection_feedback_052.sql
10. reflection_read_rpc_052.sql
## 未完成の公開境界
保存、設定変更、保護者同意、コメントの公開RPCは未完成。内部関数の権限を単純に開放しない。
## リリース条件
- 架空データのみの隔離DBで全SQLを実行し、構文・依存関係を検証。
- 選手本人、担当コーチ、未担当コーチ、別チーム、未ログイン、紐付け済み保護者、解除後の保護者を検証。
- 同時更新、重複作成、設定履歴、同意撤回、イベント対象者を検証。
- バックアップ復元と既存機能の回帰テスト。
- JavaScriptテスト合格だけではDBの合格とみなさない。
