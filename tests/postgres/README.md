# 練習メニュー配信の PostgreSQL テスト

`training_access_fixture.sql` は使い捨ての PostgreSQL に架空データを作り、行レベルセキュリティで練習メニューの閲覧範囲を検証します。アプリや既存Supabaseとは独立したサンプルです。メニューの対象区分や認証済みユーザーの与え方は検証用に定義しています。

```sh
container="$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)"
trap 'docker stop "$container" >/dev/null' EXIT
until docker exec "$container" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; do
  sleep 1
done
docker exec -i "$container" psql -U postgres -d postgres -v ON_ERROR_STOP=1 \
  < tests/postgres/training_access_fixture.sql
```

コンテナはポートを公開せず、検証用のテーブル・ロールは最後にロールバックします。組み込みのテストはコーチ、配信対象の選手、複数選手に紐づいた保護者、別チーム、未ログイン、所属無効化を確認します。対象者が未設定の限定メニューはコーチのみに表示します。

実際のSupabaseの列・ポリシーは [読み取り監査](../../supabase/audits/invites_and_training.sql) で確認し、実アカウントによる検証も行います。このSQLは本番用マイグレーションとして使用しません。

候補の公開処理は、所属が有効なコーチだけが呼び出せます。チーム全体と選手指定を明示的に選び、選手指定が空、対象者が別チーム・退会済み、または同じ選手が重複している場合は拒否します。対象の登録と下書きの公開は一緒に行われます。失敗時の下書き維持と、公開後に同じリクエストを送っても配信先が広がらないことを検証します。

## PostgREST を経由した確認

```sh
sh tests/postgres/run_training_postgrest.sh
```

PostgreSQL・PostgREST・テスト実行側が、外部ネットワークを持たない同一コンテナネットワーク名前空間を共有します。待ち受けポートは公開しません。テスト専用JWTと非特権DBロールで、月間一覧の条件、別チーム、匿名、誤った署名、下書き、配信の確定をHTTP経由で確認します。実際のSupabase Authからの発行・認証は別途検証します。

同じHTTPテストでは、選手本人の日誌（練習内容と距離）の作成・編集も確認します。同時の作成リクエストは一件になり、後から同じ日を作成し直しても原文は上書きされません。別選手、保護者、コーチ、別チーム、所属解除済み、未ログインの読み書きと、作成後の日誌の所有者変更を拒否します。保護者・コーチの閲覧権限を追加する場合は、別の仕様とテストが必要です。
