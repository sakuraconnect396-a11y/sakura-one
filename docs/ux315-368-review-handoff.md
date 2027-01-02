# UX315–368 独立改善54件の一括再現・Codex統合引継ぎ

2027-01-01。#124 の54件（head 453aed6e2df0c85e42760edc2982c78584668731）を固定。以前の43件再現後に11個のスクリプトを手動適用する必要があったところを、今回1コマンドにまとめた。新たな画面修正、正式1.0の完成条件追加ではない。

## 1. 自動再現

[旧入力の準備](ux315-342-review-handoff.md) と同じ86個の #120 固定レビュー資産を入力する。基点 index SHA256 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。既に357以降を適用した出力は入力にしない。

```sh
unshare -Urn python3 -I -B -O scripts/reproduce_ux315_368_review.py "$INPUT" "$NEW_OUTPUT"
unshare -Urn python3 -I -B -O tests/ux315_368_review_reproduction.py "$INPUT"
```

- マニフェスト scripts/ux315_368_review_manifest.json SHA256 239d3f334973c59ad4846e70a9a045b08030eb61200545d8a7fe07213632dbce。54個のスクリプト・順序・全入力・各段階の出力hashを固定。旧342/357マニフェスト、スクリプト、試験は変更せず保存。旧357マニフェストのartifactメタデータは342由来の値を残していたが、旧357実行側は正しい別の固定hashで照合していた。今回はマニフェスト記載のartifact値も最新の実物と一致しなければ拒否する。
- 90ファイル $NEW_OUTPUT/dist は旧43ステップ再現＋11個手動追加のUX368候補と全ファイルバイト一致。index fc719c00f0d81bb016077a3978d1788790579345d857dfe68ba61167a0a2db8c、artifact 9c7789d6570cd3baf6b27971da64b198d2846d06509c6771210816a7164d52a2。以前のUX368 exact Auth20/20合格と同一ハッシュ。今回はブラウザー試験を繰り返していない。
- Python -Oで一括再現と12拒否ケース（既存出力、入れ子出力、入力index/moduleの破損・欠落・余分・symlink、早期／末尾script改変、script欠落、manifest順序入替・欠落）を確認。入力不変、失敗時中間出力なし、OS隔離lo送受信0。

**レビュー専用・配信不可。** 90資産にはテスト用・過去版moduleと既に1.1へ延期された端末Push関連が含まれ、逆に完全配信に必要な資産が不足する。生成物全体を正式候補へコピーしてはいけない。正式候補の51資産・サービスワーカー・端末Push延期制御を維持し、必要差分のみを別隔離ブランチへ取り込む。

## 2. 正式候補 #125 と最新54件の重複・追加資産

Codex #125 3fcbcb6e17da38e85e46286b872fcee0211a957a（CI11/11）を読み取り専用で取得。固定公開β314の48資産をマニフェストと全件照合（offline.htmlは固定SW内埋込HTMLの同一hash）。#125自身のstageをネットワーク隔離で実行、51資産、依存グラフ合格、index a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0、SW 1d80deef335c4c81127d93c9ba84cf8b70b75c88a638fca17ae60f688749cb22、artifact 95f211ad5f72cce80ca29723592c6a46d9fd39fa85f3fe82902d0a51e4e10d72。以前の延期解消確認と同一hash、同じPush検証は繰り返していない。

共通#120に対する行単位比較（SequenceMatcher autojunk=False、同一変更行および内包挿入・同位置挿入を検査）：UX54件226ハンク、正式候補44ハンク、直接の重複1箇所（共通index2320行、reset）。統合時は goalPendingUx332.clear()、standardReviewPendingUx356.clear()、Codexの招待欄非表示・closeCoachInviteJoin315()・resetScopedCoach315() と全既存後処理を維持。**315で除去済みの closeChatPushV1();chatPushDeviceV1=null; および端末Push設定・3moduleを復活させない。** 行重複の少なさは意味上の競合なしを保証しない。

追加生成moduleは4個、そのうち最新indexに直接参照される3個（#125には未収録）。これらの生成・依存確認を一緒に行い、ファイル不足を避ける。54件がすべて採用される場合の参照であり、個別採用時は独自に依存を評価する。

| 最終参照 | SHA256 |
|---|---|
| parent-inbox-ux368.mjs | 66acfb48ea0999751b3cca5f94230be036bf53915370ad62896a0aa8effe8bd2 |
| diary-trend-ux344.mjs | 05a5ad1a310ab4572544e938b43004afce76683a947128a74ad2994f184ed0b3 |
| parent-fees-ux318.mjs | 879ab2e34e793bef57d40541c163ca94b4a768f2983d32e60b0e83ae5516ff2e |

parent-inbox-ux316.mjs は368の固定入力用中間物（最新index直接参照0）、同じ候補の最終配信に必須とはみなさない。再現用には保持する。実配信への組込は、実際に採用する差分の完全依存グラフと既存Auth・三役検証を再使用し実施。既存のリリース判定を増やさない。

## 3. 実施していない作業

#125へ統合・マージ・公開・実DB変更・新規要件追加は実施なし。独立UXは54件のまま。個々の修正／新旧両engine結果は対応する各docs/ux315–368に保存済み。所有者の再入力・PC作業・追加費用は不要。
