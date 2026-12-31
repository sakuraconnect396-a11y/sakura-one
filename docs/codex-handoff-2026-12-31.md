# SAKURA ONE Ver.1.0 Codex 引き継ぎ

更新: 2026-12-31 JST

## 作業を再開する際の注意

- 本番DB・本番Auth/SMTP・Storage・Edge Function・cronへの変更は禁止。正式公開も未承認。
- 実在会員データ、パスワード、PAT、SMTP/Vault鍵は読まない・表示しない・記録しない。
- 追加費用0円。端末PushはVer.1.1以降へ延期。Ver.1.0ではアプリ内未読表示とAuthメールを維持。
- ローカルブランチはリモートPRより古い。`git reset`、`git clean`、checkoutによる上書き、rebase、stash/popでローカル作業を捨てない。まずPR headとこの作業ツリーを比較する。

## PR #125

- URL: https://github.com/sakuraconnect396-a11y/sakura-one/pull/125
- 状態: open / draft / not merged
- base: `codex/pg17-family-restore-314`
- head branch: `codex/v1-external-integration-315`
- 2026-12-31確認時のhead: `5a6b3ddf92b92aa1ac5cd19af5a63eee6348622f`
- CI: 11本中8本success、3本in_progress、failureなし（直近確認時）。CIを無意味に再実行せず、同一headの完了を確認する。
- #124は独立。PRのマージ、本番変更、正式公開はしていない。

## 今回までの変更・成果

1. 端末Pushを1.0完成条件から除外。`sw.js`はPush handlerを保持したまま受信通知表示をoffにし、キャッシュ版を進めた。in-app通知/未読・Authメールは維持。旧Push表示前提テストを無表示テストへ更新。PR内CIの直前headでは11/11合格。
2. PRの`SAKURA_ONE_SPEC.md`、`docs/v1-315-integration.md`、`docs/v1-device-checklist.md`でPush延期を記録。iPhone実機票の33/34はPushでなくin-app通知・logout後の表示消去を確認する内容へ変更。Android端末は未用意なので未確認のまま。
3. Auth設定バックアップの実装はSupabase公式仕様と照合済み。正しいGETは`/v1/projects/{ref}/config/auth`、Bearer PATを使い、必要なfine-grained permissionは`Auth config: Read only` / `auth_config_read`。scoped PATは`sbp_fc`で始まりManagement APIに対応。公式仕様上、認証拒否は401、許可不足は403。
4. 保存済み`sbp_fc` tokenでHTTP 401が再発したが、token実体は持たず、値の欠落・期限・失効・アカウント違いを特定できない。再入力・再発行・権限拡大は依頼していない。スクリプトはGET成功後だけ暗号化パスフレーズを要求する。
5. `scripts/backup_supabase_auth_config_owner_v1.py`のAPIエラー診断を更新。許可形式に合うAPI code、missing permission名、request idのみ記録し、response body/message/tokenは出さない。`tests/auth_config_backup_order_v1.py`の7合成テストはローカル合格。
6. `scripts/restore_production_owner_v1.py`に復元後の`vault.secrets`行数だけを調べる検査を追加。秘密値・鍵は読み込まない。0なら復元DB内にVault復号対象行がないと表示、1件以上なら本番鍵なしではVault復号未検証と表示する。
7. 移行・切り戻しの315 addendumをPRに追加し、DBバックアップ・復元、Auth/Vault、iPhone確認、Push停止の順と停止条件を整理。本番で実施した記録ではなく計画。
8. private backup directoryは`0700`、最新のDB/roles暗号化ファイルとmanifestは`0600`。2026-12-31 09:05Z manifestのSHA256両件はPCで再照合し`OK`。古い06:51Z archiveも残っているが今回のmanifest対象外。削除しない。

## Auth 401の判断

- URL、Bearer方式、project ref、prefix検査は仕様と一致。token prefixとDashboard上のtoken行だけでは有効性は証明できない。
- HTTP 401はtoken認証失敗を示す。期限切れ・失効・コピー不足・別アカウント等は区別不能。scope不足単独なら公式APIの通常分類は403。`auth_config_read`以上への権限拡大やlegacy PATへの置き換えはしない。
- Supabase MCPにはAuth config GETを直接実行するread toolが見当たらず、管理APIのOAuth資格情報もこの作業環境には渡されていない。トークンを別経路で読む試みはしない。
- 代替: Dashboardで見える非秘密設定を所有者だけの暗号化メモに記録。SMTP secretは既存のSMTP事業者保管庫/パスワード管理庫から保全。これは完全なAuth config archiveと同等ではない。SMTP secretを再発行しない。
- 公式資料: https://supabase.com/docs/reference/api/v1-get-auth-service-config ; https://supabase.com/docs/guides/platform/personal-access-tokens

## Vaultの現在地・次の検査

- 以前、架空Vault secretを使う隔離PG17合成試験では暗号化・復号まで合格した記録がある。
- 所有者の実DBアーカイブ復元は`Isolated PostgreSQL 17 restore: PASS`と報告済み。実際のVault root keyをロードしていないため、実アーカイブ内Vaultの復号判定は未実施。旧報告でproduction `vault.secrets`が0行だったが、これは作成済みアーカイブを実際に復元した行数の証明ではない。
- 新コードのVault行数検査を合成PG17でCI検証する。ローカルで`tests/restore_roles_pg17_v1.py`を実行したところ、sandboxがUnix socket作成を`Operation not permitted`で拒否して起動できず、ローカル試験は環境制限。DBや本番には接続していない。PR CIを使う。
- CI後、所有者による対象archiveの1回の隔離restoreが必要なら、既知の最新DB・roles・SHA256SUMSを使う。スクリプトはswapが有効なら停止するため、以前の運用どおり作業時だけswapを止め、完了後に復帰を確認する。出力は件数と`vault_status`だけを共有し、秘密や行内容は共有しない。これは合格済みの通常restoreの繰り返しではなく、新しいVault row-count確認のための限定作業。

## 既存データ保護と本番移行

- DB/roles暗号化archiveのmanifest検証は合格。実PG17 restoreも所有者報告で合格。ここから導入環境に書き込んだ事実はない。
- Storageは過去のread-only metadata checkで実object 0件と報告。Auth/SMTP実設定archiveは401で未取得。Vault実archive row count未確認。
- 本番スキーマ/実効権限は候補と未一致、外部チーム315関数は未導入と過去read-only inspectionで確認。新しい移行SQLを本番に適用しない。バックアップ後差分・関数owner・RLS・trigger/cron共存の照合後、隔離で差分と補償用SQLを通してから、所有者の別承認を待つ。
- 本番に既存のnotification trigger、Push maintenance cron、`send-push` Edge Functionが有効。Push表示OFFだけではサーバー送信は止まらない。承認なしで触らない。`notification_preference_check`と日次reminderを止めない。
- 切り戻しは旧配信物だけ戻せるか、migrationの補償SQLか、別クラスタ復元かを影響別に分ける。旧backupで稼働DBを上書きしない。315の実本番移行/rollback往復は未検証。

## 実機準備

- `docs/v1-device-checklist.md`はVer.1.0のPushを外してin-app通知に置き換え済み（PR branch）。iPhone Safariで架空データだけを使う。
- 315候補のiPhone向け隔離HTTPS URLはまだ用意されていない。公開サイトや本番URLを使って試験しない。Android端末もないため、その欄は未確認。
- 次の担当は、追加費用なしのローカル/隔離HTTPS配信物とGoTrue/PostgRESTを用意できる方法を先に確認し、到達先URLとデータが全て架空であることを確認する。WebKit/browser regressionなど既に合格済みの自動試験は不要に繰り返さない。

## ローカル未コミット作業（保存状態）

現在のローカルbranch `codex/v1-external-integration-315` は`c20db22`で、PR remote headとは一致しない。以下の変更は作業ツリー上に残す。削除・reset・cleanをしない。ローカルの古い`docs/v1-315-integration.md`はPR remoteの追記を含まないため、次回はremote headから読み、ローカルファイルでremoteを上書きしない。

Tracked modified:

- `.github/workflows/v1-local-verify.yml`
- `docs/v1-315-integration.md`
- `scripts/backup_beta_owner_v1.py`
- `sw.js`
- `tests/backup_beta_owner_v1.py`
- `tests/backup_prompt_v1.py`
- `tests/reflection-052/notification-entry.mjs`

Untracked source files:

- `scripts/backup_production_owner_v1.py`
- `scripts/backup_supabase_auth_config_owner_v1.py`
- `scripts/restore_production_owner_v1.py`
- `scripts/verify_production_psql_readonly_v1.sh`
- `tests/auth_config_backup_order_v1.py`
- `tests/backup_production_owner_v1.py`
- `tests/push_deferred_v1.py`
- `tests/restore_roles_pg17_v1.py`

`git diff --check` passed. These files were not staged or committed locally. The newer versions are present on PR branch as noted above; compare before copying. No database exports, credentials, PATs, SMTP/Vault secrets, or decrypted rows are in these listed source files.

## 次の担当の順番

1. PR #125 headがこのhandoff記載のSHAより進んでいないか確認し、5a6b…の11 CI完了を確認。失敗だけ調査。
2. `tests/restore_roles_pg17_v1.py`のCIがVault row-count追加後に成功したか確認。ローカルsocket sandbox拒否は再現済みなのでローカルで繰り返さない。
3. Auth 401の改善コードが最新PRに含まれることを確認。token再入力を求めず、Dashboard画面から既に確認済みの期限・プロジェクト範囲・Auth config Read onlyを再質問しない。
4. PRのVault行数検査、Device checklist、migration/rollback addendumがすべて含まれるかを確認。
5. 残る所有者作業だけをまとめる: 最新scriptでの限定Vault row-count restore（必要時）、Auth設定の完全保全のための認証成立または同等の安全な代替、iPhone隔離HTTPS操作。Push受信は要求しない。Androidは未確認と残す。
6. どの本番変更・配信も、具体的な差分と復旧手順を示してから別途承認を待つ。
