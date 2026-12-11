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
