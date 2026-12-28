# β271 定例以外の予定名を読みやすくする（自由タイトル）

本人12/27 22:16「定期以外は文言も自由に決めれるように」「うちが個人○○なだけ」。個人予定メモv2の実保存は別ゲート（[現況](beta270-memo-live-gate-20261227.md)）。一般の既存カレンダーにも自由に付けた予定名が見えるか確認した。

## 実β270を再現
合同練習で設定した架空の「スピード強化」は既存分類に必要な保存値「合同練習 ／ スピード強化」、拠点「世田谷クラス」を含む。390px三役で月間セルに「世田谷 合同練習 ／ スピード強化」が並び、2行省略のため肝心の「スピード強化」がまったく見えず「世田谷 合同…」になる。予定名を入力済みなのに一覧から判別できない。

## β271
- 登録済みチーム合同練習の表示だけ、月間セルで時刻→任意入力名（例：スピード強化）→拠点名を別行にする。未入力の固定名称「合同練習」も省略せず先に表示。登録済みの通常練習や定例拠点表示は旧通り。複数同日＋件数・祝日・実績・出欠状態・絞込みは変更しない。accessible name/ツールチップ/日付詳細は保存値「合同練習 ／ …」と拠点を維持。
- コーチ全体・選手別の日別表では合同練習の任意名を先に表示し、タップで従来の全文・メニュー・場所・備考を確認。保護者/選手の既存日誌実績と共有範囲は改変しない。ご家庭の出欠カレンダーでも同一表示関数から任意名を表示。
- タイトルの保存値、合同練習判定、登録曜日・選手範囲、出欠処理、権限、APIは変更しない。個人予定・メモ・日誌に合同練習の文字を自由入力した場合は解析しない。コーチだけのメモv2はdisabledのまま、実DB・本番・通知・費用・実利用者変更なし。Codex #118の内部・対象選択と独立。

## 再現と検証
```sh
python scripts/prepare_beta271_custom_joint_title_v1.py <exact-beta270-dist-copy>
SAKURA_TEST_ENGINE=chromium python tests/beta271_custom_joint_calendar_browser.py <dist>
SAKURA_TEST_ENGINE=webkit python tests/beta271_custom_joint_calendar_browser.py <dist>
SAKURA_LARGE=1 SAKURA_TEST_ENGINE=webkit python tests/beta271_custom_joint_calendar_browser.py <dist>
python scripts/check_beta_auth_release_v1.py <dist> --chromium "$SAKURA_TEST_CHROMIUM"
```
三役の390px通常で旧/新比較、320px125%/390px200%全HTTP架空。原文/拠点/時刻・通常練習・デフォルト合同練習・日付詳細、コーチ全体/選手別の下の日別一覧、家庭出欠カレンダーを確認。実iPhone・実アカウントは未検証。

最終HTML `228a5bf67a089ac8acd53313f61d344407d784239ef30228596c2a4cd63fd7bd`、artifact `075c9fcd0d7fea4110cbd41a000ed818adff4537722afd3f22c9e01aef986489`。変更はβ indexのみ、他モジュール/デモ/フラグ維持。
既存β251/252/255/257/260はChromiumとWPE WebKit両方で回帰合格（登録済み出欠/振替・家族月間・選手別大会を含む）。最終版新テストは三役320px125%/390px200%両engine合格。
最終exact dist認証ゲート Chromium/WPE WebKit各10、計20件合格。
