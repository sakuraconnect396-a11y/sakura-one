# UX315–383 独立改善69件の一括再現・Codex引継ぎ

2027-01-01。#124 のUX69件（検証済みhead 782807b59e5a52543e1d804f8c8583fa3b307fdc）を固定する。60件固定版＋9手動適用＋追加モジュールの準備を、完全ハッシュ照合付きの1コマンドにまとめた。個別改善は既存の各docs/ux315–383を参照。新機能、新規UI修正、正式1.0条件の追加ではない。以前の固定版は比較用に維持する。

## 1. 入力と安全な一括再現

[60件の資料](ux315-374-review-handoff.md)の87資産に、公開β314の固定元資産 reflection-app-242.mjs を追加して88資産にする。元資産のSHA256は #125 scripts/v1_rc314.sha256 と照合済みの c16b20bb5f5198d53207a68d0e01ca1a765c9e17e17632f03acfef402179a76e。元の team-notes-283.js も必要。#120 index SHA256 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。すでにUXを適用した出力を入力しない。

    unshare -Urn python3 -I -B -O scripts/reproduce_ux315_383_review.py "$INPUT" "$NEW_OUTPUT"
    unshare -Urn python3 -I -B -O tests/ux315_383_review_reproduction.py "$INPUT"

- 固定manifest scripts/ux315_383_review_manifest.json SHA256 7265fc14eb1bc11a2b0b2d557fc2d3a5b403d904649ffea56f9296fb737d25c9。88入力、69個のスクリプトと各ステップ出力、97最終資産を照合。
- 最終 index 3bf66f1393d0a9c95ae76cb713b462069b20bd3367c1623b08380592e38d1c3b、artifact 538b3219d26a1ff52e6d1e462ec1f9ca392fb10730fd3e700a90d06767113984。既に新旧ブラウザ比較とexact Auth20/20を確認したUX383と97資産全バイト一致。今回は再現の検証であり、同じブラウザ試験の繰り返しではない。
- Python -Oでも正常1＋拒否14（既存・入れ子出力、index/元通知・ノート・振返りmodule破損、入力欠落・余分・symlink、最終/早期script改変・欠落、manifest改変2）。入力不変、失敗出力・一時物なし。OSネット隔離内で実行。

**レビュー専用・配信不可。** 97資産には過去の中間物・テスト・延期Push関連資産が含まれ、完全な配信物に必要な資産も不足する。正式候補への一括コピー・公開は禁止。採用する差分を正式候補の完全51資産に意味統合し、端末Push延期を維持する。

## 2. 現在の正式候補との統合時注意

#125 head 34bde8e6fd511d048a27ff0b01ae9377b6983657、2027/1/1 14:15 JST CI12/12。#124の検証済みhead CI9/9。#125のstage生成物は旧3fcbcb6から変更なし（[独立試験資料](v1-315-browser-independent-review-20270101.md)）。このPRで#125・正式候補を変更しない。

既報の直接重複2物理行について、UX383まで採用する場合は以下すべての処理を保持する（[60件時点の比較](ux315-374-review-handoff.md)および[UX383資料](ux383-reflection-comment-draft.md)）。

| 共通#120 indexの行 | モコ側で保持 | 正式候補側で保持 |
|---|---|---|
| 2320 reset | goalPendingUx332.clear(); standardReviewPendingUx356.clear(); reflectionCommentDraftUx383=new Map(); | 招待・担当範囲の初期化 closeCoachInviteJoin315()/coachInviteJoin315非表示/resetScopedCoach315() 等、既存の後処理。延期済端末PushのcloseChatPushV1(); chatPushDeviceV1=null;を復活させない |
| 12640 team21.onchange / refresh21.onclick | refresh21.onclickの冒頭 if(athleteWriteV1\|\|!rosterDiscardUx371())return; | team21.onchange admin分岐 ensureLocationAdmin164(); void revealExternalManager315(); |

これは既知の重複と個別アンカーの確認をまとめたもの。今回の一括再現は#125との新たな意味統合ではない。特に対象拠点・参加対象・チーム切替・所属再取得・logout時にUXの未保存入力が漏れず、既存の権限と安全な処理が維持されることは統合後に確認する。端末Pushの3moduleを復活させない。

## 3. 最終参照module（69件すべて採用する場合）

| 最終参照 | SHA256 |
|---|---|
| parent-inbox-ux368.mjs | 66acfb48ea0999751b3cca5f94230be036bf53915370ad62896a0aa8effe8bd2 |
| diary-trend-ux375.mjs | 42e9839cf44d468788a1981c46045c69d5ea446e84ea25ab964d047d89fe3643 |
| parent-fees-ux318.mjs | 879ab2e34e793bef57d40541c163ca94b4a768f2983d32e60b0e83ae5516ff2e |
| chat-scoped-foreground-ux369.mjs | 1bc2acd1b5acc2664f7c3d50147741aee660e829fa034213d7440e3f88546c22 |
| team-notes-ux374.js | a8a2633f10bb39c336a0849399776b2f2eaf12981f52510936e394263fa448a2 |
| reflection-app-ux383.mjs | 24fe554c2918c787d20a24f74a4a5b1c68c49931815efa5b146c3d125634bb33 |

UX344、UX316、UX370の旧中間moduleは最終indexから直接参照されない。元6資産は公開β314の固定表・以前の#125 stageと照合済み。必要となるものだけ採用する。既に個別テスト済みのUXを何度も作り直さず、正式版のリリースを優先する。独立UXは今後の改善候補であり、69件すべてをVer.1.0の必須条件としない。本番変更・正式公開・課金なし、本人の再入力やPC操作なし。
