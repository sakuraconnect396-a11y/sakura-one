# 2026-12-31 正式版1.0 公開保留

PR #125 fc48d69 の11ワークフロー成功。PG17復元試験はその11本に含まれない。追加修正はローカルで試験。GitHub Pages の sw.js は sakura-one-034。315の実機試験には使わない。PCの既存beta315配信物にもSupabase接続先が含まれ、実機への配信不可。

## 本番移行の停止理由

scripts/check_315_dependencies_readonly.sql で315の隔離SQLが参照する関数定義を照合した。15条件で13シグネチャ、8件欠落、5件本文不一致。本文の差は空白差も含み得る。既知のどの段階にも一致しない。判定だけで機能差は確定しない。

- 未導入は出欠履歴、予定重複防止、practice_roster_v1 と sakura_private の5件。旧版復帰用に架空の旧定義を作らない。
- 相違は notify_attendance_change、notify_team_event、notify_training_menu、register_event_athletes、update_attendance_time。通知3件は postgres 所有、SECURITY DEFINER、anon と authenticated の直接実行不可。通知先と未読生成を維持する。旧定義・所有者・ACL・トリガーをスキーマ限定資料から保全し、隔離で新旧の発火回数と送信対象を照合する。
- drafts の隔離ガードを外さない。v1-migration-314.md の順で差分と補償SQLを隔離検証し、v1-rollback-runbook.md に従う。新規テーブルに書込みがあれば削除せず停止継続。旧版と互換性のある差分統合が必要。Push送信停止も承認待ち。移行・再開・公開は未承認。

## 所有者PCでの限定確認

Ubuntuでこのブランチのルートから実行。ほかの作業を閉じ、メモリ余裕と swap の表示が /dev/sdc だけであることを確認。異なる場合は中止。下の括弧内は一時停止したswapを終了時に戻す。復帰しない場合は sudo swapon /dev/sdc を実行して再確認。復号用パスフレーズは本人端末の非表示入力のみ。チャットへ送らない。

```bash
(
  set -eu
  test "$(swapon --show=NAME --noheadings --raw)" = /dev/sdc
  sudo swapoff /dev/sdc
  trap 'sudo swapon /dev/sdc && swapon --show' EXIT
  p="$HOME/.local/share/sakura-one-private/sakura-production-20261231T090547Z"
  python3 -B scripts/restore_production_owner_v1.py --vault-only "$p-database.dump.gpg" "$p-roles.sql.gpg" "$p-SHA256SUMS"
  python3 -B scripts/backup_supabase_auth_config_owner_v1.py --dashboard
)
```

Vaultは実DBで0件。保存済みダンプは別判定。両ファイルのハッシュ検証後、DBをtmpfs内で復号しVaultのCOPYだけを数える。SQLは実行しない。0件のみ通過。欠落・破損・1件以上は停止。件数と判定のみ共有。

Dashboard方式は通信なし。手元で表示設定を転記し、SMTPパスワード欄の代わりに既存保管庫の項目名だけを入力。最後に20文字以上の保管用パスフレーズを入力し保管庫で保全。暗号化と復号一致、チェックサム作成まで行う。項目が不明なら中止。部分記録であり、401の解消、全設定の保全、SMTP資格情報の復旧・テスト送信を証明しない。PAT再入力・権限拡張は不要。

隔離HTTPSと架空の認証・APIがそろうまで端末試験は開始しない。準備後は v1-device-checklist.md を使用する。Android未確認。
