# 管理者PCの定期バックアップ案

今回は未設定。報告済みの暗号化バックアップ・Drive保管・整合性確認と互換部分の復元はそのまま保持する。この案は別承認後に管理者の Linux PC でだけ使う。実DBへの書込、復元、自動削除、Drive同期、課金サービスの登録は行わない。

## 初回のみ

1. 管理者専用の暗号化ディスク、暗号化スワップまたはスワップ無効、十分な空き容量の tmpfs /dev/shm を確認。Python 3.11以上、PostgreSQL 17クライアント、GnuPG、findmnt、systemdユーザーサービスが必要。実機でダンプとロールファイル合計より余裕のある容量を確保する。
2. 下記で非公開領域にコードと停止状態のユニットを配置する。既存の同名ファイルがあれば自動で上書きしない。更新は差分確認後に行う。
   ```sh
   umask 077
   mkdir -p ~/.config/sakura-backup/public-keys ~/.local/share/sakura-backup ~/.local/lib/sakura-backup ~/.config/systemd/user
   cp -n scripts/backup_beta_owner_v1.py scripts/periodic_backup_v1.py ~/.local/lib/sakura-backup/
   cp -n ops/backup/sakura-beta-backup.{service,timer} ~/.config/systemd/user/
   systemd-analyze --user verify ~/.config/systemd/user/sakura-beta-backup.{service,timer}
   ```
3. 管理者が ~/.config/sakura-backup 内でのみ準備する。ca.crt は信頼済みのプロジェクトCA、pgpass は既存の読取可能な接続情報を使うlibpq形式で、対象はβ専用の直接接続ホスト・ポート5432・postgres。どちらも所有者専用0600、ディレクトリは0700。環境変数・コマンド引数・Git・共有ドライブ・チャットにパスワードを書かない。直接接続できないPCでは [既存手順](v1-return-249.md)の対象プロジェクト専用セッションプーラーを確認し、ユニットに --host を追記してから検証する。
4. public-keys は専用のGnuPGホーム。オフライン保管した復号鍵に対応する公開鍵のみを登録。所有者が別経路で確認した40桁の公開鍵指紋を public.conf に RECIPIENT=指紋 の形式で記入。鍵の真正性・有効期限と別端末での復号を確認。秘密鍵はこのジョブに渡さない。
5. 実行前の隔離試験はリポジトリで `python3 -B tests/periodic_backup_v1.py`。テスト用PG17と使い捨て鍵のみを使う。実運用の設定・試行は別承認後に限る。

## 承認後の運用

- 最初は `systemctl --user daemon-reload` と `systemctl --user start sakura-beta-backup.service` で一度だけ取得。日付はUTC。保存先は ~/.local/share/sakura-backup/sakura-beta-YYYYMMDD。完了した日別ディレクトリだけを対象に、中で `sha256sum -c SHA256SUMS` を実行。ファイル名が .pending- で始まる領域やメモリ上の作業ディレクトリを転送しない。同日の既存結果が一致すればスキップ、不一致なら上書きせず停止。チェックサムは破損検出用で、改ざん対策には独立保管したハッシュとも照合する。
- 別の非公開暗号化環境で `gpg --output backup.tar --decrypt backup.tar.gpg`。内容が database.dump、roles.sql、SHA256SUMS の3件だけであることを確認し、新規の空フォルダ内に展開。内側のハッシュも確認。既存の [隔離復元手順](v1-return-249.md) に従い、ロール、拡張、Auth、Vault、Storage実体を別々に確認する。DBの論理ダンプだけでは完全復元にならない。
- 検証後に `systemctl --user enable --now sakura-beta-backup.timer` で毎日日本時間4時。PC停止中は次にユーザーマネージャが起動した時に未実施分を1回補う。毎日成功する保証はない。翌朝に `systemctl --user status sakura-beta-backup.service` と日付・空き容量・ハッシュを確認。障害時は保存物を残し、接続・権限・容量・公開鍵期限を確認。停止は `systemctl --user disable --now sakura-beta-backup.timer`。実行中の処理は完了を待つ。
- Driveへの転送は既存の非公開保管手順を利用し、暗号文と外側の照合ファイルだけを扱う。再取得して照合する。運用者の承認なしに共有設定、実環境、保持世代を変更しない。異常終了時に残った作業領域も機密として扱う。
