# Ver.1.0 統合確認（β220）

PR #113 の 65de22f を起点とする。モコのブランチや公開ファイルは更新しない。
招待の変更は静的配信物のローカルコピーにだけ適用する。HTML の SHA-256 が異なる場合は処理を停止する。
後続版へ取り込むときは招待の送信、所属の再取得、入力の解除をまとめて見直す。
公開時のバージョンとキャッシュの更新はこの候補に含めない。

## 再現方法

β220 の全静的ファイルを含む作業用コピーを用意し、次を実行する。
ブラウザ試験は通信を架空の応答に置き換える。公開先への書き込み、実アカウント、送信鍵は不要。

```sh
python3 scripts/prepare_v1_invite_readback.py "$CANDIDATE"
export SAKURA_TEST_CHROMIUM=/usr/bin/chromium
python3 tests/v1_invite_readback_browser.py "$CANDIDATE"
SAKURA_TEST_ENGINE=webkit python3 tests/v1_invite_readback_browser.py "$CANDIDATE"
for version in 177 196 213 214; do
  python3 tests/beta${version}_*browser.py "$CANDIDATE" || exit 1
done
npm ci --prefix tests/reflection-052 --ignore-scripts
node tests/reflection-052/family-course-age.mjs
node tests/push-worker-v1.test.mjs
node tests/reflection-052/push-worker-db.mjs
node tests/reflection-052/chat-web-push-worker.mjs
```

## 判定条件

- 招待応答が不明で所属が一時的に空でも、再確認は読み取りのみ。遅れて反映された場合は最初の送信だけで完了する。再送は入力の解除と再入力後に限る。
- 選手の月謝取得は0件。保護者は紐付いた選手だけを閲覧でき、紐付け解除後は対象外。匿名・他チーム・権限取消後のアクセスも確認する。
- 旧カタログの monthly_fees_member_read は出欠管理権限を参照する。試験では drafts/family_course_age_v1.sql 適用後の保護者限定条件を使用する。本番のポリシー、ビュー、RPC の同等性は未確認。旧カタログだけで正式版の安全性を判定しない。
- 通常通知の送信準備失敗は待機後に再試行する。許可後の結果不明は自動再送しない。チャット通知も同じチケットで二度送らない。実配信の到達性は別途確認が必要。
