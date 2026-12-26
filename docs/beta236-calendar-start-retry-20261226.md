# β236 統合候補：保護者ホームのお子さん選択＋三画面の予定再取得

現在公開中のβ235（Site source `735ae03718c6b15baf8832995c4a52884172a17f`）に、未公開のお子さん選択候補と次の共通改善をまとめる。

- コーチ・選手・保護者共通の予定画面は、最初の所属情報や選手・拠点・親子紐付け情報の取得失敗後、エラー文だけで再取得ボタンがなかった。「予定を再読み込み」を追加。未取得と予定なしは区別。
- 所属取得失敗は所属から、選択チーム取得失敗は同じチームのみ再試行。ホームからの出欠導線も復旧後に開く。大会入力先の推測は行わず、既存の意図取消を維持。
- 認証世代・所属世代・ユーザー・チーム・DOM接続・ボタン有効状態を確認。古い遷移やログアウト後は再取得しない。GETのみ、権限やDBは変更しない。
- 子の選択は既存の紐付け範囲だけ。月謝は保護者のみ、本人共有日誌等の権限維持。

## 再現
β235 index SHA256 `5ebfd567b8a7b5872b6b2ebbb87ecbaee4bc61112f686c1023eb9cbeafa608d1` を先に `prepare_parent_home_child_picker_candidate_v1.py` に入力→中間 SHA `77c5fb3cc05562fb83efdce80ad0be9dda22684dfd2abc6de394e58c26e7c11e`。その後 `python scripts/prepare_beta236_calendar_start_retry_v1.py <child-picker-index> <combined-index>`。
完成 index SHA `73e59b521cbfd194343ae27a897b8c900dbb51f065b58cf9be52616c75cfefa8` / dist artifact SHA `ac7f059bb805e7d9b8553301cfe6cbc3eb82fd31506faae99108fae1cb1841e0`。他ファイル差分なし。18:15に前回と全distハッシュ一致を確認。

## 検証
17:45–17:51のローカル架空API: 旧候補で三役割の所属取得503後に再取得ボタンがないことを再現。統合候補の `tests/beta236_calendar_start_retry_browser.py`、Chromium・Linux WPE WebKit 26.5、320px/125%で三役割の所属・チーム初期取得503、同チーム再取得、ホーム出欠復旧、親の兄弟切替、古いボタン、ログアウト、横はみ出し、出欠書込みなしを成功確認。
既存回帰：Chromium/WebKitのβ236子選択、β222予定未取得/年間表示、β223ホーム出欠。Chromiumのβ204カレンダー絞込、β187大会表示3役割、β201/225/129/173/200親子・月謝・育成。JS3構文成功。前回の認証ゲートは途中まで成功したが、実行環境停止で最終結果未確認。**公開前に全ゲート再実行必須**。
実ユーザー・実Auth/DB/RLS/実通知/通常本番・費用変更なし。実機・外部メール検証は含まない。

## Codex統合候補への引継ぎ
#118（head `72f7d21071d489a22725365eedfe061a262bf4a4`）はβ235、#116、#117のレビュー専用候補。CI 11ワークフロー成功確認。次の統合では本差分を照合・再試験する。元ブランチを上書きせず、DB適用・本番公開・バックアップ・実機試験は別途。

## 公開結果（18:23 JST）
18:15以降、同一artifactを再構成し必要な認証リリースゲートを最初から実行。Chromium + WPE WebKit 10ファイルずつ全成功。6桁/8桁・先頭0・7桁拒否、429保護、本人照合、招待、ログイン・ログアウトを確認。最終 index `73e59b521cbfd194343ae27a897b8c900dbb51f065b58cf9be52616c75cfefa8` / artifact `ac7f059bb805e7d9b8553301cfe6cbc3eb82fd31506faae99108fae1cb1841e0`。
本人の17:18:49の通常β反映判断委任に基づいて、単独候補ではなく子選択＋三画面共通改善をまとめてβ236に反映した。最新β235と#118のhead不変を確認。Sites source `63c577dd2766cefd3856b20bb33dfa0fe2e9e369`、saved version `appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_450ffaa201ec8191bc9c4fe30c23f38e`、deployment `appgdep_6b2f87ac45fc819188b8a5873abf46d6` succeeded、公開HTMLのbyte exact一致確認。元の通常本番・DB・Auth設定・通知・費用は無変更。今後の#118統合には今回の差分を取り込み改めてテストする。
