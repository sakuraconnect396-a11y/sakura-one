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
9. reflection_privacy_052.sql
10. reflection_feedback_052.sql
11. reflection_read_rpc_052.sql
## 未完成の公開境界
保存、テンプレート設定変更、コメントの公開RPCは未完成。保護者共有は選手本人の期間別設定のみを使用し、旧 parent_shared は認可に使用しない。内部関数の権限を単純に開放しない。
## リリース条件
- 架空データのみの隔離DBで全SQLを実行し、構文・依存関係を検証。
- 選手本人、担当コーチ、未担当コーチ、別チーム、未ログイン、紐付け済み保護者、解除後の保護者を検証。
- 同時更新、重複作成、設定履歴、同意撤回、イベント対象者を検証。
- 4種類それぞれの初期非公開、提出前非公開、過去提出への遡及共有、OFF直後の遮断、紐付け解除、所属解除、代理設定拒否を検証。直接SELECTと履歴RPCの双方で確認。
- バックアップ復元と既存機能の回帰テスト。
- JavaScriptテスト合格だけではDBの合格とみなさない。
