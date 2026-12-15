# 本番DB確認の引き継ぎ（ChatGPT向け）

Ver.1.0 の移行前に、本番Supabase DBの「定義」だけを読み取り専用で採取し、隔離環境の参照値と照合する。**アプリの行データは読まない。書き込み・DDL・設定変更をしない。** 検証日 2026-12-15、対象は本番プロジェクト（`svpuclllwqcyqyvfsrse.supabase.co`）。対象の候補SQLはリポジトリの `drafts/` にある。

## してほしいこと（すべて SELECT のみ）

1. `scripts/v1_catalog_fingerprint.sql` を実行し、16行の `区分|件数|sha256` をそのまま返す。
2. `python3 scripts/check_v1_legacy.py` が出力する SQL を実行し、`137|[]` のような1行を返す。
3. `scripts/check_beta_schema_052.sql` を実行し、返った JSON 1行を返す。
4. `scripts/check_beta_access_052.sql` を実行し、返った JSON 1行を返す。
5. `show server_version;` の結果を返す。

SQL はそのままクエリとして実行できる（psql でも Supabase の SQL エディタでも可）。返すのは上の出力の生テキストだけでよい。表の行・メールアドレス・トークン・接続文字列は不要。出力に含まれるのは列名・制約名・関数名・権限のメタデータだけ。

## 参照値（隔離環境で生成した期待値）

`bash scripts/v1_catalog_report.sh local` で再生成できる。`v1_catalog_fingerprint.sql` の16区分は次のとおり。

| 区分 | 件数 | sha256 |
| --- | --- | --- |
| `client_memberships` | 2 | `d38c266bf8a33fb92e6ee8f94989122f719da746d2db0c5d83f0b539d5eb07d3` |
| `client_role_security` | 2 | `c6112e33cba02e2b44882bbfbbb96257d42c7bb6e695dbc27e04d9e79f506603` |
| `column_access` | 277 | `31a681a75550da9d61930697e1d91495fa976e99fd64ee4e7bf90b04e222fa6f` |
| `column_grant_options` | 1096 | `d1cd973a8e945d6c62990782bbcaa1cde33d68038d5c482ecdad9746b0d1ed5d` |
| `columns` | 137 | `86ad8b5b96ab5c9c0b842a5d19ac5f21358388e3296a5312c5260cdb915bc851` |
| `constraints` | 85 | `84d320370c77976c283fbf25af013ea4d38fd1c1d53fcb48bbd256c1dbb829b2` |
| `defaults` | 44 | `24f4da18ea8587c48bd392913f98f95910b2251d0b4d6b5a7e7e8bc8a03edf49` |
| `function_access` | 34 | `1bf0bc2d5cf0ffb28f44e3ea3effb9cc048ebbc6e0d25b280cf7749a3c35ffba` |
| `function_grant_options` | 34 | `903693d6ee44e52a649f4fd751f4fe48fa68a18b34d51797dc1a9d5c4f8cc690` |
| `function_owners` | 17 | `15b8fb0cb1b0c4b24fe5f57ebb13d17091d97f1be844e0c894d6c70ef6855127` |
| `functions` | 17 | `c67af282b765fc54c9380734b8e1df2b98c4347e5059a7febcdbf72c14ee1304` |
| `policies` | 33 | `46c2c465f2ae96a5a4d67918498ab096c244d3da5ac60bb4f0bbdb9038297f75` |
| `relation_security` | 16 | `49aa1a38f2459f338ef4bec45ec05b51bcfdd18b8905663954a28fb8db353b13` |
| `table_access` | 37 | `5f75e6783e6a01606acca845ba4f4a402121f847c133e25469e3ba74eb74bdc9` |
| `table_grant_options` | 224 | `033841cc7c6c36ed1a5208374610407121c59c28d395b8ec53a515c58d35a256` |
| `triggers` | 7 | `debd9fdb032a1833fabbe89e52f1476fde73c48c2f24acc6d87771496b4d1e7d` |

旧版列の照合: `137|[]`（137列・差分なし）。
移行前の本番なら、`check_beta_schema_052.sql` は `"state": "base_missing_or_unprotected"`、`check_beta_access_052.sql` は `"state": "blocked"` になる。

## 判定

- **一致**: fingerprint の16行がすべて上表と同じ、旧版列が `137|[]`、beta-schema が `base_missing_or_unprotected`、beta-access が `blocked`。このとき移行差分の適用判断に進める。
- **保留**: 1区分でも件数かハッシュが違う、または beta-schema / beta-access が別の状態。差分をそのまま返してもらう（権限や定義を自動で変えない）。
- **中止**: 接続が読み取り専用でない、対象外のテーブルや関数が増減している、PostgreSQL が16未満、取得の途中で接続が切れた。

## 返し方

上の5つの出力を、そのままの順で返す。分かる範囲で「一致／保留／中止」の一言を添えてもらえると早い。値はこの会話に貼って構わない（定義のメタデータのみ）。接続情報や鍵は貼らない。

## こちらで比べる場合

返ってきた出力を4つのファイル（`fingerprint.txt` / `legacy-columns.txt` / `beta-schema.txt` / `beta-access.json`）に保存し、`bash scripts/v1_catalog_report.sh compare <参照ディレクトリ> <採取ディレクトリ>` で機械的に照合できる。参照ディレクトリは `bash scripts/v1_catalog_report.sh local` の出力先。

この手順は本番に対して一度も実行していない。道具と手順は隔離環境（架空の旧版スキーマと使い捨ての接続文字列）で、採取から比較・一致判定まで通ることを確認済み。
