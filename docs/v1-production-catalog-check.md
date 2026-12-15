# 本番カタログ照合パック（読み取り専用）

本番の定義・権限・関数・RLSを、承認済みの読み取り専用接続で採取し、隔離環境の参照値と機械的に比較するための手順と道具。**アプリの行データは取得しない。DDL・DMLは実行しない。** この文書は手順であり、2026年12月15日時点で本番への実行はしていない。

## 何を比べるか

`scripts/v1_catalog_fingerprint.sql` が返す8区分（旧版16テーブルと17関数が対象）:

- `columns`（137列）, `constraints`（85件）, `defaults`（44件）, `policies`（33件）
- `table_access`（37件）, `column_access`（277件）, `function_access`（34件）, `triggers`（7件）
- 付与の選択肢: `client_role_security`, `client_memberships`, `function_owners`, `table_grant_options`, `column_grant_options`, `function_grant_options`

加えて、旧版列の照合（`scripts/check_v1_legacy.py`、137列・差分0が基準）、移行先の前提（`scripts/check_beta_schema_052.sql`）、候補版の実行権限（`scripts/check_beta_access_052.sql`）を同時に採取する。区分ごとに件数とSHA-256が一致しているかを見る。件数が同じでもハッシュが違えば不一致として扱う。

## 手順

1. 参照値を作る（隔離環境、本番不要）。

   ```sh
   bash scripts/v1_catalog_report.sh local
   ```

   `tests/fixtures/legacy_catalog_platform.sql`・`legacy_catalog_schema.sql`・`legacy_table_grants_v1.sql` を使い捨てクラスタに流し、`fingerprint.txt` / `legacy-columns.txt` / `beta-schema.txt` / `beta-access.json` / `server-version.txt` を出力する。ここでの値が比較の基準になる。

2. 承認後に本番から採取する。接続情報は環境変数だけで渡し、引数・Git・チャット・CI・ログに残さない。

   ```sh
   SAKURA_CATALOG_DSN='...' bash scripts/v1_catalog_report.sh production --confirm-read-only
   ```

   スクリプトは `default_transaction_read_only=on`、`statement_timeout`、`lock_timeout` を設定し、接続後に読み取り専用であることを確認できなければ中止する。出力は既定で `/tmp` 配下。Gitへは入れない。

3. 比較する。

   ```sh
   bash scripts/v1_catalog_report.sh compare <参照ディレクトリ> <採取ディレクトリ>
   ```

   終了値0＝一致、1＝差分あり（保留）、2＝引数・前提の誤り。

## 判定基準

- **一致**: 4ファイルがすべて同一で、8区分の件数とハッシュが一致。移行前の本番が旧版と同一であることを示す。この状態でのみ移行差分の適用判断に進む。
- **保留**: 1区分でも差分がある。権限や定義を自動で変更しない。差分の内容を確認し、承認済みの差分SQLと戻し手順を作り直す。
- **中止**: 次のいずれか。接続が読み取り専用でない／対象外のテーブル・関数・ロールが増減している／PostgreSQLの版が16未満でロール所属の選択肢が取れない／取得中に接続が切れた／承認範囲外の操作が必要になった。

版差に関する注意: PostgreSQLの版や検索パスによって定義の文字列表現が変わり得る。参照側と採取側で同じ版のスクリプトを使い、版が違う場合は差分の内容を確認してから判定する。

## 記録する項目（非公開の作業台帳へ）

担当者、日時（UTC）、候補SHA、直前公開SHA、参照値の作成日時、採取した版、8区分の結果、差分の有無、判定（一致・保留・中止）、承認者。個人情報・接続情報・鍵は台帳にも書かない。

## この照合で分からないこと

- 行データの内容、件数、整合性（別途、承認済みのバックアップ復元で確認する）。
- Storageのバケット設定・ファイル本体・署名付きURLの失効（[アルバム・認証の復元判定](v1-storage-auth-recovery.md)）。
- Authのプロジェクト設定、メールテンプレート、外部通知の配送経路。
- 実際の利用者権限での操作結果（RLSの判定は定義の一致であって、行ごとの可否の実測ではない）。
