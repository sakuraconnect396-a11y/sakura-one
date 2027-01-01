# UX384 連絡を確認したのに赤い未読が残るケースの修正

2027-01-01、独立レビュー #124。ユーザー方針（内容を実際に見て既読が確認できた場合に赤マークを消す）を維持する。

## 再現した事象と改善

複数の連絡ページを開いた状態で既読処理の応答が遅延し、その間に30件を超える別の本文を明示的に見ると、旧 drainViewed307 は最初の30件だけ送信して待ちキュー全体を消す。最後の数件は既読に反映されず、再度本文を開く操作が必要になる。通常の1ページ表示だけで必ず発生する問題ではない。

- 修正はキュー処理だけ。1バッチ最大30件の既存API制約を維持し、現在の閲覧範囲・接続・未読条件を満たすIDだけを処理。31件目以降の明示閲覧IDを保持し、既存の正規readback完了後に順次処理する。
- 実際に開いていない連絡は既読にしない。失敗・結果不明時は既存の確認操作を待ち、不明なPOSTを自動再送しない。チーム画面の更新・logoutなどによる旧画面の無効化処理は維持。アプリの送信内容、宛先、返信、設定、DB/RLS、API、端末Push延期には変更なし。

## 隔離した新旧比較

架空36件（30＋6）を読み込み、最初の1件のタップに対する既読応答を保留。33件の本文を明示閲覧するDOMイベントを送った後、応答を返す。連絡2件は見ない。複数ページのキュー上限を再現するための操作であり、実機で33回を短時間にタップしたという主張ではない。

| 項目 | 変更前 | 変更後 |
|---|---:|---:|
| 実際に確認した架空の連絡 | 34 | 34 |
| 既読反映されたID | 31 | 34 |
| 残る赤い未読 | 5 | 2 |
| 既読APIバッチ長 | 1,30 | 1,30,3 |
| 実際に未確認の2件への書込 | 0 | 0 |

コーチ・選手・保護者、320px/125%、390px/200%、Chromium/WebKit、新旧各6経路×両engine＝24比較。390pxでは初回既読結果読み戻し失敗も再現し、手動の「既読の反映を確認する」を押すまでは追加送信なし。POSTは架空のサーバーでcommit後503を返し、正規readbackで確認したIDを再送しない。既存の閲覧権限、未確認2件、横あふれ無し、架空の連絡送信0。別途各engine新旧logout各1経路で遅延中キューを破棄し、追加POST0。

## 再現と統合の注意

固定69件のレビュー資産から別コピーで実施する。

    cp -pr "$UX383" "$UX384"
    unshare -Urn python3 -I -B -O scripts/prepare_ux384_chat_view_queue.py "$UX384"
    unshare -Urn python3 tests/ux384_chat_view_queue_browser.py "$UX383" --baseline
    unshare -Urn python3 tests/ux384_chat_view_queue_browser.py "$UX384"

UX383 index 3bf66f1393d0a9c95ae76cb713b462069b20bd3367c1623b08380592e38d1c3b と chat-scoped-foreground-ux369.mjs SHA 1bc2acd1b5acc2664f7c3d50147741aee660e829fa034213d7440e3f88546c22 を固定。最終 index 2b49eb2983c5d364809a20d760844e912796d8caba66f9b81ab271e9fd053bc5、新module chat-scoped-foreground-ux384.mjs SHA 613920c9c89119bb6d7679d218785b6288bde23acc8bbeba5af43fc7bb2059b3、98資産digest e6d3105a415c580aa4c2b9ff88685be582eb358248957475d92ea145d238b0f1。元moduleは保持する。Python -O誤index/module拒否、入力不変を確認。
#125 head34bde8eの元moduleは固定表で以前と同じSHA f6942565d092baea1d5b44c662617244cc62b44e9d270b0aa980ffea53240133。新moduleはUX369を内包して置換するので、両方を重複配信する必要はない。正式候補と意味統合していない。固定69件再現＋今回個別overlayで確認。レビュー物98資産の全面コピー、公開・実データ変更、端末Push復活は禁止。実iPhone・実Auth/DB・実際のネット速度測定は行っていない。

追加回帰：beta307_read_notice_browser.py は各engine19経路、ux369_group_reply_fold_browser.py は各engine6経路、すべて成功。新旧比較4プロセス＋exact Auth gate 1プロセスと追加回帰4プロセスの終了コード0。Auth20/20最終マーカーのindex・artifactは上記と完全一致。両OS隔離でlo送受信0。#125の4overlayとstageには今回のmodule/アンカー変更なし。既知直接重複2箇所は前回資料のまま。
