# iPhoneから行う保全の判断と認証試験

## ① 実バックアップ

**現状は実行保留。** [Supabaseのバックアップ](https://supabase.com/docs/guides/platform/backups)ではFreeに定期エクスポートを推奨。DBにStorageの実体は含まれない。[別プロジェクトへの復元](https://supabase.com/docs/guides/platform/clone-project)は有料プラン・物理バックアップが必要。[Branching](https://supabase.com/docs/guides/deployment/branching)も初期状態ではデータを複製しない。Restore、プラン変更、クレジット購入はしない。

### 管理者PCを使わない選択肢

- チームが個人情報を扱うことを許可した、管理者専用の非公開Linux環境をiPhoneのSafariまたはSSHで操作する。外部からアクセスできるポート、画面記録、共同編集、不要な拡張機能・起動処理を無効にする。GitHub Actions、公開リポジトリ、チャット、共有プレビューにダンプを置かない。
- 既存の許可済み環境がないときの候補は個人用GitHub Codespaces。[公式料金](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)の個人Free枠は月120コア時間相当と15 GB-month。個人アカウントの[利用状況](https://github.com/settings/billing)で残量と課金先を確認。無料枠を超えても課金されない設定、保存期間中の容量、Supabase側の無料転送残量、第三者環境への持出許可が確認できない場合は作成・転送しない。停止中もストレージ消費がある。無許可の環境で代替しない。
- [対象プロジェクト](https://supabase.com/dashboard/project/ueyiqauadzsghsvwchhj)のConnectからSession poolerのホスト名のみを確認。ポート5432。チームが認めた管理者が既存DBパスワードを端末内で入力する。接続文字列やパスワードをチャット、シェル履歴、環境変数に貼らない。直接接続する場合は --host を省略。管理者の暗号化領域を使い、下記のパスとホストを置き換える。Python 3.11以上、PG17クライアント、Linuxのmemfdとprocfsが必要。

```sh
umask 077
python3 scripts/backup_beta_owner_v1.py /private/export --prompt --host SESSION_POOLER_HOST --ca /private/ca.crt
```

--prompt は非表示入力したパスワードを匿名メモリファイルに書き、子プロセスにパスのみ渡す。既存の.pgpassは不要。隔離PG17のSCRAM接続で確認済み。実プール接続、TLS、権限、無料残枠は未確認。失敗時は条件を弱めず停止。

DBのほか、全ロール、Storage本体、Auth設定を同一時点で管理者の別の暗号化保管先へ保全する。クラウド作業領域だけに残さない。[管理者手順](v1-owner-handoff.md)の5・6に従い、外部通信・実送信を遮断した別環境で整合性と復元を確認する。クラウドの一時ディスクやこのCodex作業領域だけでは保全完了にしない。

## ② 3権限の試験

`bash tests/run_recovery_otp_candidate_v1.sh --family` は通信を外部から隔離したGoTrueとMailpitで毎回別の架空アカウントを作成。3人の確認メール、ログアウト・再ログイン後のID、既存コーチ所属、同一選手に対する選手・保護者の招待消費、親子関係を確認する。コーチはaccept_inviteの対象外。実メールには使わない。

実経路は専用受信箱とテストチームを指定し、実バックアップ確保とチャッピーとの書込み調整後に限定。既存利用者は対象外。試験メール送信の許可は取得済み。

## ③ 権限

チャッピーのみが適用する。適用条件と逆移行は[引き渡し資料](v1-owner-handoff.md)を参照。前回の構造確認とSQLレビューは繰り返さない。
