# UX315–396 独立改善82件の一括再現・Codex引継ぎ

2027-01-02 JST。#124 の個別検証済み82件（head 6169536213181912b798f71af5a034b8f213c1e0）を固定する。従来の77件＋5個別overlayから1コマンドにまとめる。正式版の完成条件を増やさず、既存UI候補の確認・必要差分の選定を容易にする。77件等の旧固定版は比較用に維持。

## 再現

[69件固定資料](ux315-383-review-handoff.md)と同じ公開β314固定静的資産と #120 基点（88入力）。#120 index SHA256 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。既にUXを適用した成果物や #125 の生成物を入力しない。

    unshare -Urn python3 -I -B -O scripts/reproduce_ux315_396_review.py "$INPUT" "$NEW_OUTPUT"
    unshare -Urn python3 -I -B -O tests/ux315_396_review_reproduction.py "$INPUT"

- manifest `scripts/ux315_396_review_manifest.json` SHA256 **3e9216ee1c2dda91cb4a668d7ad218faf635b3978696c80603cbdc253351a7bf**。88入力、82個別overlayの内容・順序・中間出力を照合、99資産の完全一致を確認する。入力不変、既存出力上書き不可。
- index **4c324b2068056f85dd65a0ad84d9cb581800321f5d7d420749e8d4aa9e98f375**、artifact SHA256 **8f8707324a6c91d8ecf32c700c784561f42f7677aac087c1f178e208f0e895fb**。
- 77件＋392〜396の個別適用と全99資産の内容一致。UX396 exact Auth20/20 と回帰42経路、旧新72比較済みの同じartifact。今回はUI変更なし、同一browser testは反復しない。

**レビュー専用・絶対に全面コピーしない。** 過去中間生成物や延期Push関連を含む99資産は完全配信物ではない。独立レビュー用の入力・出力を #125 の51資産と混同しない。正式候補の準備を止めず、正式版完成後に安全な必要差分を意味統合できる。公開・DB・料金変更なし。

## 独立改善の選定

以下は採用時の優先度の提案であって、新しいリリース条件ではない。既に正式候補で解決済みなら採用しない。個々のUI変更を独立採用する場合、元overlayは固定入力の連続適用専用なので、コードを意味統合する。無理に全82件を正式版へ取り込まない。

| 観点 | 代表例 |
|---|---|
| 入力消失・重複操作防止 | 332 目標保存結果照合、348 一括月誤更新防止、351 欠席下書き可視化、355 朝コンディション入力、356 標準確認、371 名簿入力、383 振返り、386 練習設定、388 日誌コメント、389 大会名簿、390 日誌共有、391 目標更新、395 ランキング条件、396 ペース一覧 |
| 出欠・保護者の普段の利用 | 315–320 保護者ホーム/通知/予定/月謝/日誌/振替、322 出欠条件、325 家族予定、338 家族メニュー、341–344 月謝/日時/集計、349 複数所属、357 複数チーム休み、366 家族カレンダー、372 文字拡大、378 今日の出欠、382 タップ範囲 |
| 読みやすさ・表示負荷 | 323–324 履歴・ペース長表、335–337 グラフ・ナビ、346 集計遅延取得、350 表幅、360–361 記録グラフ・PB、374 ノート遅延生成、376 年間報告、387 成長グラフ |

追加5件の具体的な再現・変更範囲は [392](ux392-injury-diary-context.md)、[393](ux393-competition-shortcut-focus.md)、[394](ux394-inventory-history-loading.md)、[395](ux395-ranking-view-refresh.md)、[396](ux396-saved-pace-read-order.md)。その他は [77件資料](ux315-391-review-handoff.md)・[69件資料](ux315-383-review-handoff.md) を参照。

## 正式候補との競合・配信asset

#125 head 34bde8e6fd511d048a27ff0b01ae9377b6983657、03:15 JST GitHub CI 12/12。#124 6169536 CI9/9。既報の直接競合2箇所を維持。
- #120 行2320 reset：goalPendingUx332、standardReviewPendingUx356、reflectionCommentDraftUx383 とCodexのcoach招待/scope処理を双方維持。延期済み端末PushのUI/SW/3moduleを復活させない。
- #120 行12640 team21.onchange/refresh21.onclick：UX371 未保存ガードとCodex管理者分岐を双方保持。UX386 のclearTrainingSettings38消去を維持。392〜396の四overlay/stageへの新規直接重複は既報なし。ただし意味統合の保証ではない。
- 395以降、ranking-shareの旧moduleと新moduleの混在を避ける。**β264ランキング初期公開/任意非公開は別の未接続隔離候補**。現β314/#125では原module、今回公開既定や本人/保護者同意・RLS変更なし。将来のβ264統合時に意味統合し、一括公開や権限変更を行わない。

全82件を採用した場合の最終参照7module：

| ファイル | SHA256 |
|---|---|
| parent-inbox-ux368.mjs | 66acfb48ea0999751b3cca5f94230be036bf53915370ad62896a0aa8effe8bd2 |
| diary-trend-ux375.mjs | 42e9839cf44d468788a1981c46045c69d5ea446e84ea25ab964d047d89fe3643 |
| parent-fees-ux318.mjs | 879ab2e34e793bef57d40541c163ca94b4a768f2983d32e60b0e83ae5516ff2e |
| chat-scoped-foreground-ux384.mjs | 613920c9c89119bb6d7679d218785b6288bde23acc8bbeba5af43fc7bb2059b3 |
| team-notes-ux374.js | a8a2633f10bb39c336a0849399776b2f2eaf12981f52510936e394263fa448a2 |
| reflection-app-ux383.mjs | 24fe554c2918c787d20a24f74a4a5b1c68c49931815efa5b146c3d125634bb33 |
| ranking-share-ux395.mjs | 566459003d814d550b43312c24f9900734b5221bc7fd1aeea5544474a63ff5aa |

原7moduleは #125 固定公開asset照合済み。旧中間moduleを復活させず、採用範囲のimport/SW整合はCodexが正式候補基点で確認。端末Pushは1.1へ延期。実機/実Authメール/実配信/本番移行は今回対象外、本人の操作を求めない。

## 一括再現試験の結果

Python -O 正常1＋拒否17（既存/入れ子出力、index/通知/ノート/振返り/ランキング元module破損、入力欠落・余剰・symlink、最終/追加UX384/追加UX395/早期script改変・欠落、manifest順序/欠落改変）。全成功、失敗出力や一時物なし、入力不変。個別適用結果と `diff -qr` 終了0、OS名前空間 lo 送受信0。新規改善数は82のまま。
