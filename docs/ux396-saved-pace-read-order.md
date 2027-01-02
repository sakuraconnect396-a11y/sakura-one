# UX396 — 保存した通過タイム一覧の応答順
2027-01-02 JST / 独立UXレビュー。正式候補・公開β・DBには適用しない。

## 再現と修正
- 保存済み設定の初回取得が遅れ、その間に利用者が新しい通過タイムを保存すると、保存後の再取得が先に完了しても、古い初回応答が新規項目を消す。古い503も同様に新しい一覧をエラーへ置換する。
- 同じマウント内で最新一覧取得の世代を管理し、従来の認証・所有者・所属・DOM確認と組み合わせる。最新の成功/失敗だけを描画する。既存ページングにも同じ判定を渡すので、旧200件ページが帰っても旧取得の次ページに進まない。
- 保存・計算、保存済み項目の内容、所有者限定アクセス、正規化や重複防止、通信失敗時の既存案内は変更しない。追加API/DB/権限/永続化なし。今回はUI読み出し順の修正であり、実環境の書込保証やサーバー整合性の変更ではない。

## 隔離再現手順
固定77レビュー（UX315–391）＋392–395 の exact index
`3e4d0a569a82176d8edbf068887aee91aa1380674f55dd283e338b4a4a6ad7b3`
へ適用。別コピーにのみ適用する。

```sh
cp -pr /tmp/beta-ux395 /tmp/beta-ux396
unshare -Urn python -I -B -O scripts/prepare_ux396_saved_pace_read_order.py /tmp/beta-ux396
# すべてネットワーク名前空間内、全ルート架空fixture、service worker無効
unshare -Urn python tests/ux396_saved_pace_read_order_browser.py /tmp/beta-ux395 --baseline
unshare -Urn python tests/ux396_saved_pace_read_order_browser.py /tmp/beta-ux396
# SAKURA_TEST_ENGINE=webkit でも同様に実行
```

最終index SHA256 `4c324b2068056f85dd65a0ad84d9cb581800321f5d7d420749e8d4aa9e98f375`。
レビュー99ファイル artifact SHA256 `8f8707324a6c91d8ecf32c700c784561f42f7677aac087c1f178e208f0e895fb`（ファイル名NUL＋各バイトSHA256の順次hash）。
Python -O で改変基点拒否、入力hash不変。#125の4 overlay/stageに同じ直接アンカーなし。既知2物理競合と7module引継ぎは従前通り。固定77レビューの一括全面コピー禁止。

## 検証
- 3役 × 2幅（320px/125%,390px/200%）× 2engine × 3応答（旧成功、旧503、旧200件ページ）× 新旧。旧成功/旧503では新規設定消失、新候補は新規項目保持。旧ページではGET 4→3（offset 0,0,200,200 → 0,0,200）。新規設定の再選択と正確な保存済み表示、意図した架空POST一本、横溢れなし、logoutで消去。
- 初回一部テストは基底fixtureの `reads` とテスト側の集計変数が衝突。専用 `pace_reads396/pace_held396` へ変更して同じartifactで再実行。製品コードは変更していない。
- 実iPhone/実メール/実DB/RLS環境は未実施。正式1.0要件を増やさずCodexの統合判断に委ねる。

## 最終結果
- 旧18×2engine / 新18×2engine = 72ケース、修正したテストfixtureで全4process成功（卒業・退会再試験と合わせて5process終了0）。
- exact 候補回帰：β295 12経路、UX354 18経路、UX324 12経路、計42経路（6process終了0）。計算・1000区間/制限・全文共有・同名設定・正確な保存済み選択を維持。
- exact Auth release gate Chromium/WebKit 20/20、上記index/artifact hashのPASS marker確認。OS network namespace lo送受信0。初回比較の終了1はfixture衝突であり、最終同じartifactの再実行で解消。
- 旧UX395別監査：卒業/退会の本人確認チェック・同一ticket再試行・旧状態の直接編集禁止（β142）、会計年度切替・CSV・通信失敗・選手親不可（UX358）、ペース入力/保存（β295）、各12経路。β142 WebKit初回5秒ログインtimeout後、同一artifact・timeout20秒の再試験6経路合格。実際の卒業/退会手続きは実施していない。
