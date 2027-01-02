# UX315–357 独立改善43件の一括再現・統合用差分確認

2026-12-31。#124（moco/ux-polish-315）のレビュー候補54278ff35c9934ac19f9964998cefffdf471b5b3まで、既存のUX315–342一括手順に続く15件も含めて固定した。15回の手動適用を省き、正式版完成後のCodex/モコの安全な取り込みを容易にする。追加の正式版完成条件ではない。

## 1. 再現

[旧UX342の入力準備](ux315-342-review-handoff.md) と同じ86ファイル（#120固定index SHA-256 `9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d`）を用いる。旧342のマニフェスト・コード・テストは変更せず比較用に保存した。旧342出力を新入力にしてはいけない。

```sh
unshare -Urn python3 -I -B -O scripts/reproduce_ux315_357_review.py "$INPUT" "$NEW_OUTPUT"
unshare -Urn python3 -I -B -O tests/ux315_357_review_reproduction.py "$INPUT"
```

- [固定マニフェスト](../scripts/ux315_357_review_manifest.json) SHA-256 `bc139eb242d4c6c7f8ee0735677265d8f920ca6ec7b6842f80f85e752e1f1076`。入力全86ファイル、43スクリプト、各段階の入力と変更内容・最終89ファイルを固定。
- 結果 `$NEW_OUTPUT/dist` のindex `0401587396686e9a97f0a48bfc2b4b2cb5b21d3ddc8fff45f4ed3ab1273d68c7`、ファイル名+内容hashによる成果物 `7c05a6c873978241431c8d9cc8c759d8612def177b6b7f54d497846cf98ab231`。旧342一括＋15個手動適用で作成した候補と全89ファイルがバイト一致し、既存UX357のexact Auth20/20合格成果物と同一hash。
- Python -Oで13経路の成功・拒否検証。特に初期/末尾スクリプト改変、欠落、順序変更、既存出力、入力内出力、破損/余分/欠落資産・シンボリックリンクを拒否。入力不変、失敗時中間成果物なし。OSネットワーク隔離でloのみ送受信0。
- 今回は再現性の改善であり追加画面修正やブラウザ再試験ではない。以前の個別検証結果は対応する各docs/ux315–357を参照する。

**完全配信物ではない。** offline.html、team-notes-283.js等の不足資産がある限定レビュー物であり、正式候補の完全配信物や本番のバックアップとは異なる。実会員・実設定・実データを読み込まない。

## 2. 最新正式候補との差分予約

#125 `59cac72fed46b759bb637dcba778ced2c3f6e090` の4外部チーム画面overlayを読み取り専用で取得し、別の #120 indexコピーだけに順番（manager, scoped coach, scoped makeup, coach invites）に適用。index `686d730826b0f83dbd5b8c5478e20172dbe32d704952a2d55f862ba37766d1cf` は旧比較と同じ。#120行単位 (SequenceMatcher, autojunk=False) では独立UX43件の変更184ハンク、外部画面変更36ハンク、同じ変更行は1箇所（#120の2320行目、reset）。行単位比較は意味上の競合がない保証ではない。

統合するときは reset 内の既存の全後処理に加え、UX332の goalPendingUx332.clear()、UX356の standardReviewPendingUx356.clear()、Codexの closeCoachInviteJoin315()・招待欄非表示・resetScopedCoach315() をすべて残す。UX345, 348, 351, 357についても、選択範囲/未保存入力/所属・担当拠点切替、通信失敗とログアウトの相互影響を検証する。

旧手順の統合節を引き続き適用。正式候補を確定してから別の隔離ブランチで必要な差分だけ取り込み、改変後hashと三役・担当拠点・失効・兄弟・通信障害・拡大表示・Auth・完全配信資産を再検証する。#125への適用、DB変更、本番/βへの公開、追加費用は今回一切なし。
