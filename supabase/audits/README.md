# 招待・練習メニューのアクセス確認

[invites_and_training.sql](invites_and_training.sql) はSupabaseのSQL Editorで実行できる読み取り専用の監査です。対象テーブルの列、RLS、権限と招待RPCの実行権限を取得します。

## 練習メニューの閲覧テスト

別のテスト用Supabaseプロジェクトに架空の2チームと独立した6アカウントを用意します。対象チームには、下表の4件を登録します。

| 設定キー | テストメニュー |
|---|---|
| `team_menu` | チーム全体に公開 |
| `targeted_menu` | 選手Aだけを対象に公開 |
| `other_menu` | 選手Bだけを対象に公開 |
| `draft_menu` | 下書き |

テスト担当者の端末に以下を環境変数として設定します。セッションやキーをチャット、ソースコード、シェル履歴に貼り付けないでください。

- `SAKURA_TEST_SUPABASE_URL`、`SAKURA_TEST_SUPABASE_PUBLISHABLE_KEY` はテスト環境のURLと公開可能キー
- `SAKURA_TEST_MENU_FIXTURES` は表のキーを各メニューのUUIDに対応させたJSONオブジェクト
- `SAKURA_TEST_TOKEN_COACH` は対象チームのコーチ、`SAKURA_TEST_TOKEN_ATHLETE` は選手A、`SAKURA_TEST_TOKEN_OTHER_ATHLETE` は選手Bの有効なアクセストークン
- `SAKURA_TEST_TOKEN_PARENT` は選手AとBの両方に紐づく保護者、`SAKURA_TEST_TOKEN_OTHER_TEAM_COACH` は別チームのコーチ、`SAKURA_TEST_TOKEN_REVOKED` は対象チームの所属を解除済みのユーザーの有効なアクセストークン

```sh
python3 supabase/audits/check_training_access.py
```

スクリプトはGETのみで、未ログインを含む7ケースを確認します。練習メニューはIDだけを問い合わせ、結果にはアカウント情報、ID、本文を出力しません。失敗が1件でもある場合、終了コードは1です。招待の発行・取消・受諾やメニューを書き込む権限は、別途テスト環境で確認します。
