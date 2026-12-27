# β268 保護者：複数月の月謝確認待ちを見やすくする

2026-12-27、本人の正式版最終指示「保護者画面の月謝優先」「既存機能の操作性・視認性」「重複表示、説明を削減」に沿った表示だけの変更。実β267 HTML SHA256 `12cea169a4d83bdf8d85da35b1e233c9067d937e9e6212b1fee1b82de5ac1f4d` と既存 parent-fees-225.mjs SHA256 `3646affbc9dbd38ca624bbb0d5feced6c9d627e84b57f79adecc3088fda3ed3a` を照合する再生成。旧moduleは残す。#118 52dc7cb の出欠・対象指定候補とは独立。

## 画面で再現・改善
- β267の保護者架空アカウント：今月のほか3か月分（期日超過、期限不明、来月分の前月期限）があると、同じコース・支払い方法説明と再払い不要の長文で3明細だけで 390px 通常文字 **387+392+364=1143px**。スクロール量が多く比較しにくい。
- 今月の個別明細と家族の合計は従来どおり先に全表示。その他の確認待ちだけ月ごとにネイティブ折りたたみ。月・金額・確認状況・期限（今日、期限超過、期限なし/不明を含む）と、支払い済みなら再払い不要、期限不明等ではコーチに確認、来月分は別であることを見える状態にする。タップしたらコース、割引内訳、方法、従来の完全な条件別注意を表示。展開時の同じ短文は非表示、日付/金額/期限は二重表示しない。現在月・既存来月以降/過去の月謝との分類は一切変更しない。
- 390px通常文字の三明細は **144+153+144=441px**（−61%、架空3件だけの実測）。大きな文字では日付・金額・状態・注意が折り返し、同じ色・明確な開閉マーカー・44px以上のタップ面を維持。既存月謝更新で同じ子の開いた月だけを保持、受領確認で履歴へ移った場合や兄弟切替で展開を引き継がない。
- 実DB・請求発行/受領/金額変更・API/RLS・通常本番・追加費用・実ユーザーへの通知なし。実利用者や物理iPhoneは未検証。既存金額の計算や読み取りスコープを変更しない。選手/コーチで保護者月謝API/画面が出ないこと、コーチの既存管理を保持することを確認。

## 再現
```sh
python scripts/prepare_beta268_fee_pending_compact_v1.py <exact-beta267-dist-copy>
SAKURA_TEST_ENGINE=chromium python tests/beta268_fee_pending_compact_browser.py <dist>
SAKURA_TEST_ENGINE=webkit python tests/beta268_fee_pending_compact_browser.py <dist>
SAKURA_BETA_DIST=<dist> node --test tests/beta268_fee_display_only.test.mjs
python scripts/check_beta_auth_release_v1.py <dist> --chromium "$SAKURA_TEST_CHROMIUM"
```
ブラウザは全ルートを架空fixtureで置換。新moduleの読取・個別/家族分類の関数は旧moduleと逐語一致。比較対象の旧版と新実装で月謝の状態、兄弟名、期限、内訳、受領状態、通信エラー、切替・ログアウト、権限を検証。

検証：320px/125%、390px/200%をChromium・WPE WebKitで全3役割。390px前後目視、月謝一覧展開・同じ子の再取得・受領済み履歴への移動・兄弟切替とlogout、他役割の読取なし。β225 missing・β236親子選択／権限は両engine、β129家族月謝・β173JST期限・β175コーチ受領/取消/通信不明/兄弟まとめ確認はChromium、旧月謝分類の単体14件と新module逐語一致テスト合格。全て架空APIのみ。

exact release gate Chromium/WebKit 各10、計20合格。大文字の月ラベルを改善したため先行gateは成果物変更を正しく検出・停止、最終一式を改めて全試験合格。index `18e14ed78fe9223571ee1654cf471b163d02e5dbaa270d0aeba48ba3f4516de3`、module `ebe3708bbe31ccd83efc8624df759fcb5ab0428cc8f426c43ce7e292ef3c927e`、artifact `1b50f234475abdfffc7dc78bafee3395ad282b57dc0fbf5d57f6244635f4f0c7`。
