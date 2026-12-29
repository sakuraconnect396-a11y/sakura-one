# SAKURA ONE β242 バックアップと権限SQL引き渡し

**現在は適用禁止。** 対象は sakura-one-beta（ueyiqauadzsghsvwchhj）だけ。チャッピーが実環境確認・適用担当。Codexは接続・適用しない。バックアップの成功通知だけで適用を開始しない。

## 代表または管理者が行う保全

1. iPhoneで [対象プロジェクト](https://supabase.com/dashboard/project/ueyiqauadzsghsvwchhj) を開き、Database → Backups で対象日時とダウンロード可否を確認。Restore は押さない。有料プラン変更、PITR有効化、DBパスワード再設定は不要。取得不能なら以下の論理エクスポートを使う。
2. 管理者PCの暗号化済み非共有領域を使用。Python 3.11以上、PostgreSQL 17のpsql・pg_dump・pg_restore・pg_dumpallをPATHへ。管理者本人がConnectでDirect connection（IPv6）またはSession pooler（IPv4）のホストを確認。ポート5432のみ。DB名postgres。直接接続はpostgres、プールはpostgres.ueyiqauadzsghsvwchhj。トランザクションプールは使わない。
3. 全スキーマの定義・全行を欠落なく読み取れる既存DB資格情報とロール定義の参照権限が必要。Dashboardログインや公開APIキーでは代用できない。既存DBパスワードを管理者端末の ~/.pgpass に host:5432:*:user:password 形式で保存し chmod 600。Windowsは %APPDATA%\\postgresql\\pgpass.conf を本人のみ読める状態にする。認証情報・ダンプ・接続文字列はチャットやGitに載せない。
4. 実際の移行に使う取得は更新・送信ジョブを止めた同一時点に揃える。停止は担当者の承認後のみ。Database設定の信頼済みCA証明書を使用。プールは接続先証明書の信頼チェーンに対応するCAを使う。TLS、権限、読み取り専用指定で失敗したら停止。検証を緩めない。

```sh
python3 scripts/backup_beta_owner_v1.py /private/export --ca /private/ca.crt
# IPv4の場合は上のコマンドに --host と実際のSession poolerホストを追加
```

パスは例。出力は新規の本人専用ディレクトリ。database.dump・roles.sql（ロールパスワードなし）・SHA256SUMSが揃い、別保管先でハッシュ照合できること。ディレクトリ作成だけでは失敗。管理対象の拡張・ロールは別環境での復元に事前準備が必要。roles.sqlを稼働先へ投入しない。

5. Storage管理者が非公開バケットを含む全オブジェクト本体を別途非公開領域へコピー。キー・件数・サイズ・内容ハッシュを照合。Auth管理者は認証設定・メールテンプレート・リダイレクト・プロバイダー・SMTP設定を保全し、秘密値の保管場所を確認。DBダンプに写真本体や外部設定は含まれない。無料残枠を超える転送は実行しない。
6. 権限のある管理者がネットワーク・送信を遮断した別環境で、信頼できるアーカイブのみ検証。単独で復元可能なPG17形式なら bash scripts/rehearse_backup_v1.sh /private/export/database.dump で一次確認。拡張等の不足や失敗は未合格。さらに同等構成の隔離先でID・所属・親子・日誌・記録・月謝・ファイルの完全性、テストIDでの再ログインと切り戻しを確認。実データで機能試験を行わない。共有するのは取得時刻・照合成否・復元成否・未解決事項のみ。

## チャッピーへの引き渡し

同梱の review-only.txt はコードレビュー専用。末尾ROLLBACKでも表ロックを取得するため稼働DBでは実行しない。下記はローカルのファイル生成だけを行う。

```sh
python3 scripts/build_revocation_v1.py beta > rehearsal.sql
python3 scripts/build_revocation_v1.py beta --emit-commit > candidate.sql
diff -u rehearsal.sql candidate.sql
```

差は最後のROLLBACKとCOMMITのみ。parent_link_readに加え出欠と親子リンクの制限を含むため全体を確認。先行SQLとの重複適用禁止。[権限手順](v1-revocation-release.md)に従う。適用条件はバックアップ保全・復元検証、同一構成での予行、PG17・postgres専用接続、適用前指紋一致、対象と変更内容への明示承認。実行はチャッピーのみ。エラー停止設定で一度だけ。結果不明時は再送せず状態照合。適用後の指紋を記録・再照合する。

復旧は確定前ならROLLBACK。確定後の逆移行は旧権限に戻るため一般アクセスを遮断し、別承認と隔離検証が必要。POST_HASHには成功時に記録した適用後の64桁の指紋を使用。事前指紋や推測値で代用しない。

```sh
python3 scripts/build_revocation_v1.py beta --restore-from "$POST_HASH" > rollback-review.sql
python3 scripts/build_revocation_v1.py beta --restore-from "$POST_HASH" --emit-commit > rollback.sql
```

対象差異や記録欠落なら実行禁止。旧権限のまま公開しない。適用後は役割変更・解除・退会前後の旧セッションと写真URL、月謝、兄弟の分離を専用テスト利用者で確認。

## 認証試験

試験専用受信箱・架空チーム・役割別の試験IDを指定。既存利用者に送信しない。実βで登録・招待消費・再設定に伴う書込みが生じる場合はチャッピーと作業先・時間を調整し、保全前に開始しない。各役割で登録またはログイン、本人確認、招待対象の照合、参加、ログアウト、再設定、同じIDでの再ログインを確認。429や結果不明時は追加送信しない。受信内容、OTP、招待コードを記録に残さない。
