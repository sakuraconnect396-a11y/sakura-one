# UX315–391 独立改善77件の一括再現・Codex引継ぎ

2027-01-01 JST。#124 のUX77件（個別検証済みhead 577cc4c0a5acff2cec7c3262fabb0975735429b0）を固定する。69件固定版と8個別overlayを完全ハッシュ照合付きの1コマンドにまとめた。既存機能のブラッシュアップ候補であり、正式版Ver.1.0の新たな完成条件ではない。既存固定版は比較用に維持する。

## 1. 同じレビュー候補を再現する

[69件固定資料](ux315-383-review-handoff.md)と同じ、公開β314の固定静的資産と #120 基点の88入力を準備（reflection-app-242.mjs および team-notes-283.js 等を含む）。#120 index SHA256 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。既にUXを適用した成果物を入力しない。

    unshare -Urn python3 -I -B -O scripts/reproduce_ux315_391_review.py "$INPUT" "$NEW_OUTPUT"
    unshare -Urn python3 -I -B -O tests/ux315_391_review_reproduction.py "$INPUT"

- manifest `scripts/ux315_391_review_manifest.json` SHA256 **f76596e96d3e5619f71476f76fbfe4c8edffd5bcc14fdeb997556064508adbe8**。88入力、77個のoverlayの内容・順序・各段階出力を検証し、98資産を再現。入力を変更せず、既存出力には上書きしない。
- 最終 index SHA256 **7d69b01e0bb64e0bf44f8af9564efcda52d5bd44ff63887617f83ffabe7d0e69**、artifact SHA256 **e94226bac53d737ba503f91014479e8bf9230befad83ab16f2c7bbc5eb827e32**。
- 69件＋8個別overlayで再現した98資産と全内容ハッシュ一致。UX391の3役・2幅・2engine旧新比較、既存回帰とexact Auth20/20を既に確認した同一artifact。この作業では新しいUI変更も同一ブラウザ検証の反復も行わない。

**レビュー専用・配信不可。** 98資産は過去の中間物・テスト・延期Push関連物を含み、完全配信に必要な資産が不足するため、正常再現しても正式候補への一括コピーや公開は不可。正式候補の完全51資産を基点に、採用する必要差分のみ意味統合する。

## 2. 追加8件の個別資料

| UX | 改善 |
|---|---|
| [384](ux384-chat-view-queue.md) | チャット閲覧済キュー30件超の取りこぼし防止 |
| [385](ux385-planner-shortcut-reveal.md) | 隠れた予定設定・貼付の導線を開く |
| [386](ux386-training-settings-drafts.md) | 練習設定の未保存入力を照合後に保持 |
| [387](ux387-competition-growth-lazy.md) | 閉じた成長グラフの過剰描画削減 |
| [388](ux388-diary-comment-edit-guard.md) | 日誌コメント編集の入力消失防止 |
| [389](ux389-event-roster-draft.md) | 大会参加選手の同カード内選択・検索保持 |
| [390](ux390-diary-sharing-readback.md) | 日誌共有設定の不明応答を自動読み取り照合 |
| [391](ux391-goal-refresh-draft.md) | 同一画面更新で未登録目標の入力消失防止 |

## 3. 正式候補との統合時注意

#125 head 34bde8e6fd511d048a27ff0b01ae9377b6983657、2027/1/1 23:45定期確認CI12/12。#124 577cc4c0 CI9/9。今回 #125 の変更なし。直接重複既報2行・意味統合時に両側の安全処理を保持（[69件資料](ux315-383-review-handoff.md)）。
- 共通 #120行2320 reset：goalPendingUx332.clear()、standardReviewPendingUx356.clear()、reflectionCommentDraftUx383=new Map() と、CodexのcloseCoachInviteJoin315()/coachInviteJoin315非表示/resetScopedCoach315()等を保持。延期済端末Pushの処理/3moduleは復活させない。
- 共通 #120行12640 team21.onchange/refresh21.onclick：UX371の未送信入力ガードとCodex admin分岐 ensureLocationAdmin164()/revealExternalManager315()をともに保持。
- UX386 clearTrainingSettings38 の下書き消去処理を保持。UX384–391の個別アンカーと現#125四overlay/stageとの直接の新規重複なし。意味的な統合保証ではなく、採用・統合後の権限、所属更新、対象拠点、端末動作は別途確認する。

## 4. 最終index参照6module（全77件を採用する場合）

| 最終参照 | SHA256 |
|---|---|
| parent-inbox-ux368.mjs | 66acfb48ea0999751b3cca5f94230be036bf53915370ad62896a0aa8effe8bd2 |
| diary-trend-ux375.mjs | 42e9839cf44d468788a1981c46045c69d5ea446e84ea25ab964d047d89fe3643 |
| parent-fees-ux318.mjs | 879ab2e34e793bef57d40541c163ca94b4a768f2983d32e60b0e83ae5516ff2e |
| chat-scoped-foreground-ux384.mjs | 613920c9c89119bb6d7679d218785b6288bde23acc8bbeba5af43fc7bb2059b3 |
| team-notes-ux374.js | a8a2633f10bb39c336a0849399776b2f2eaf12981f52510936e394263fa448a2 |
| reflection-app-ux383.mjs | 24fe554c2918c787d20a24f74a4a5b1c68c49931815efa5b146c3d125634bb33 |

UX384はUX369の内容を保持し置換する。UX316/344/369/370等の旧中間moduleを復活させない。元6moduleは #125 の固定公開資産と照合済み。正式版の作業を妨げず、安全に採用できるものを後から意味統合する。本番DB・公開β314・正式配信・費用変更なし、本人の再入力やPC操作不要。

## 5. 一括再現の隔離試験結果
Python -O 正常1＋拒否15：既存/入れ子出力、index・通知・ノート・振り返り元module破損、入力欠落・余分・symlink、最終/早期/今回追加UX384のscript改変・欠落、manifest順序・欠落改変。全合格、入力不変、失敗出力や一時ファイルなし、OS隔離lo送受信0。新しいUI変更はなく、77件の改善数は増やさない。
