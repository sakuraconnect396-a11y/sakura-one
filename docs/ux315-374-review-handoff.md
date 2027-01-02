# UX315–374 独立改善60件の一括再現・Codex引継ぎ

2027-01-01。#124 のUX60件（head f10b18e076f57bace8b0fb18caaca5a1eefcf23b）を固定。54件の固定再現に加え、6個の追加スクリプトとノート元資産の準備順序が必要だった手順を1コマンドにまとめた。別の実装や正式1.0の完成条件追加ではない。既存28/43/54件の検証結果は置き換えない。

## 1. 材料と一括再現

docs/ux315-368-review-handoff.md の86資産に、固定公開β314の team-notes-283.js 1個を追加した87資産を入力する。このファイルの SHA256 は 76ef3abd455403fcc3b43deb82f94af1846dd7fedbc433aba0ed6e68a1cd288b（#125 scripts/v1_rc314.sha256 と一致）。#120 index SHA256 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。すでにUXを適用した出力を入力にしない。

    unshare -Urn python3 -I -B -O scripts/reproduce_ux315_374_review.py "$INPUT" "$NEW_OUTPUT"
    unshare -Urn python3 -I -B -O tests/ux315_374_review_reproduction.py "$INPUT"

- マニフェスト scripts/ux315_374_review_manifest.json SHA256 03d5843013842959526e12b31ee74fd3177d300445eae300f354abdda20a101a。60 overlay・87入力・各出力と94最終資産の全SHAを照合。既存342/357/368版の再現物は比較用に保持。
- 94個の全ファイルが以前の54件一括＋6個個別適用のUX374とバイト一致（diff -qr 差分0）。index f68dc403a414c1c5cf9ac45801eb00f4e1cc5070d835e2741f97919271f28149、artifact d11caaa482adc0ee4d63d81100d2b710169138d8cc920e9d785659dabb2fb231。UX374 exact Auth20/20合格済み候補そのもの、新規ブラウザ試験は繰り返していない。
- Python -O下、正常1＋拒否13（既存出力/入れ子出力、index/旧module/新ノートmoduleの破損、入力欠落/余分/symlink、最終と早期script改変、script欠落、manifest改変2）。入力不変、失敗時出力・中間生成物無し、OSネット隔離lo送受信0。

**レビュー専用・配信不可。** 94資産には旧・テスト用・延期Push資産が含まれ、完全配信に必要な資産も不足する。この全体を正式候補・公開版にコピーしてはいけない。正式候補の51資産と端末Push延期を維持し、採用する差分だけ隔離環境で意味統合する。

## 2. 最新60件と正式候補 #125 の直接重複

#125 head 3fcbcb6e17da38e85e46286b872fcee0211a957a、CI11/11。変更なし。固定公開48資産を全SHA照合後に、当該head自身のstage_external_315.py を隔離実行。生成51資産、index a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0、SW 1d80deef335c4c81127d93c9ba84cf8b70b75c88a638fca17ae60f688749cb22、artifact 95f211ad5f72cce80ca29723592c6a46d9fd39fa85f3fe82902d0a51e4e10d72。既知hashと一致、同じ端末Push動作試験は繰り返さない。

共通#120 index に対して UX60 の238ハンクと正式候補の44ハンクを SequenceMatcher(autojunk=False) で比較（変更行の交差、内包・同位置の挿入を判定）。**直接重複は2箇所**。54件時点のresetに加え、新たに名簿のUX371の変更が同一物理行で重なる。セミコロンで区切った差分は別処理であり、片方を採用しただけではもう一方の処理が失われる。

| 共通indexの行（1始まり） | モコ側で保持 | Codex側で保持 |
|---|---|---|
| 2320 reset | goalPendingUx332.clear(); standardReviewPendingUx356.clear(); | closeCoachInviteJoin315(); coachInviteJoin315非表示; resetScopedCoach315(); 端末PushのcloseChatPushV1(); chatPushDeviceV1=null;削除 |
| 12640 team21.onchangeとrefresh21.onclickが同一行 | refresh21.onclickの冒頭で if(athleteWriteV1\|\|!rosterDiscardUx371())return; を保持（未保存・送信中の一覧更新防止） | team21.onchangeのadmin分岐で ensureLocationAdmin164(); void revealExternalManager315(); を保持 |

2箇所とも他の処理は元の意図・権限を維持する。特にチーム切替・ログアウトの初期化、入力破棄確認の対象（同一チーム一覧更新のみ）、初代管理者表示と担当コーチ権限、端末Push延期を統合後も独立検証する。単純な同一行の上書き、未解決conflictの無条件accept、終端scriptの丸ごとコピーを避ける。これは競合箇所の報告であり、実際の統合・マージは未実施。行重複だけで意味の競合なしとは言えない。

## 3. 必要になる最終参照module（60件すべて採用した場合）

以下5個を候補に追加するため、元5資産について両方のレビュー物と#125 stageで全バイト一致確認済（parent-inbox-307.mjs、chat-scoped-foreground-307.mjs、parent-fees-268.mjs、diary-trend-v265.mjs、team-notes-283.js）。古いmoduleの中間出力も再現には使うが、最終indexで直接参照がないものを配信に増やさない。

| 最終参照 | SHA256 |
|---|---|
| parent-inbox-ux368.mjs | 66acfb48ea0999751b3cca5f94230be036bf53915370ad62896a0aa8effe8bd2 |
| diary-trend-ux344.mjs | 05a5ad1a310ab4572544e938b43004afce76683a947128a74ad2994f184ed0b3 |
| parent-fees-ux318.mjs | 879ab2e34e793bef57d40541c163ca94b4a768f2983d32e60b0e83ae5516ff2e |
| chat-scoped-foreground-ux369.mjs | 1bc2acd1b5acc2664f7c3d50147741aee660e829fa034213d7440e3f88546c22 |
| team-notes-ux374.js | a8a2633f10bb39c336a0849399776b2f2eaf12981f52510936e394263fa448a2 |

parent-inbox-ux316.mjs と team-notes-ux370.js は中間物。5個はすべて正式版に必須という意味ではない。採用単位に合わせ個別依存を判断する。実配信資産の完全性、既存Auth・3役回帰等はCodex側で従来通り検証。本番の設定・アカウント・データ変更・公開・課金なし、正式1.0条件追加なし。所有者の再入力やPC操作は不要。
