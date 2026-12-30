# 正式版1.0候補の隔離検証と実機確認

2026年12月30日。#122 の a11c48c が指定した48資産から生成した候補を使用。公開・本番DB変更・実メール送信は行っていない。#121 の外部チーム発行は別の検証対象。

## PCで再現する場合

PostgreSQL 17、psycopg 3、Python、Node、PlaywrightのChromiumとWebKitを使用。アプリのログイン情報やバックアップは不要。テスト用の空の環境で行い、PG接続設定やクラウド認証情報を引き継がない。対象はリポジトリ内の架空のデータと検証専用ビルドだけ。ビルド手順は [統合記録](v1-final-314.md) を参照。出力先の絶対パスには従来のテストが識別できるよう beta を含める。

- index.html の SHA256 は `9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d`。
- `SAKURA_BETA_DIST` は候補の絶対パス、`SAKURA_TEST_CHROMIUM` はローカルの実行ファイル。Nodeは tests/reflection-052 のロックファイルに固定した依存を使う。
- 下記の画面試験はβ251〜314のうちこの候補向けのもの。初期公開設定を変える別案 beta264_ranking_default_choice は専用のSQL・画面が必要。現行の同意、取消、きょうだい、他チームの範囲は ranking_share_cutover で確認する。
- β313以降は出欠の範囲外行を含む応答を全件拒否。初期設定の案内は未読バッジと区別する。β307以降は本文表示で既読にする。旧版の期待値を残すため試験のオプションを分けた。

```bash
set -eu
python3 -B tests/stage_modules_314.py
python3 -B tests/pg17_family_restore_314.py
node --test --test-concurrency=2 tests/*.test.mjs
python3 -B tests/ranking_share_cutover_browser.py "$SAKURA_BETA_DIST"
for engine in chromium webkit; do
  export SAKURA_TEST_ENGINE="$engine"
  python3 -B tests/beta178_pwa_worker_browser.py "$SAKURA_BETA_DIST" "$engine"
  for t in tests/beta{25,26,27,28,29,30,31}*browser.py tests/v1_{schedule_targets,invite_readback}_browser.py; do
    case "$t" in
      tests/beta264_ranking_default_choice_browser.py) continue ;;
      tests/beta257_*|tests/beta259_*|tests/beta261_*) mode=--beta314 ;;
      tests/beta269_*|tests/beta288_*|tests/beta290_*) mode=--auto-read ;;
      *) mode=--app-only ;;
    esac
    python3 -B "$t" "$SAKURA_BETA_DIST" "$mode"
  done
done
python3 scripts/check_beta_auth_release_v1.py "$SAKURA_BETA_DIST" --chromium "$SAKURA_TEST_CHROMIUM"
```

## 復元と限界

- PCではLinuxのネットワーク名前空間を分離し、ループバックだけでGoTrue v2.177.0を起動。PG17.12は一時Unixソケットだけを使用。Docker版の tests/v1_restore_family_314.py の処理をローカル実行用に接続し、架空の4人で復元した。PC専用の起動環境はPRに含めない。
- 別クラスタへ復元後、auth内16表の件数、4人のIDとメール認証方式、親子参照、日誌・月謝の試験値を照合。既存セッション、更新、再ログインを確認し、誤ったパスワードと復元前後にログアウト済みの更新要求を拒否。表の件数一致は各列の完全一致を証明しない。
- RLSは別の試験で三役・他チーム・所属解除・匿名を分けて検証。実環境のAuth設定、外部認証、MFA、メール配送、Vault、Storage実体の復旧は対象外。

## 公開前に残る確認

1. モコの変更と統合する範囲をレビューで決め、対象コミット・ビルドを固定する。現在の公開βや旧GitHub Pagesで候補の実機試験を代用しない。
2. 本番から隔離したHTTPS環境と架空4アカウントを準備できてから、[実機チェックリスト](v1-device-checklist.md) を実施。iPhone Safariとホーム画面、Android Chromeとホーム画面で、保護者のきょうだい切替、ログアウト後の別チーム、招待、日誌、予定、出欠、月謝の二重操作、非公開画像を確認する。
3. 機内モードでWi-Fiも切り、ホーム画面から再起動。前の利用者の画面やAPI応答が出ず、接続復帰後に最新の内容が出ることを確認。実機での通知許可・取消・カメラ・文字拡大も記録する。
4. 公開前に、承認されたスキーマ情報、権限、移行順、バックアップと切り戻し、無料枠、運用担当と未成年者の公開同意を照合。Auth・SMTP変更時は [認証検査手順](beta-auth-release-gate-20261226.md) に従い、6桁・8桁の隔離CIと許可済みの試験メールを確認する。
5. 最終候補そのものに対して両ブラウザの検査を再実行。実機未確認・権限漏れ・二重反映があれば公開保留。本番変更と正式公開には別途オーナーの承認が必要。
