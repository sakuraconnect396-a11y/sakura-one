# UX315–410 独立改善96件の固定レビュー・引継ぎ

2027-01-02 JST。#124 head `20ee6ebb2abc9b17f16681f467dbb35ce24434e0` の96件を、固定92＋4個の手動overlayから一括再現にまとめた。新しいアプリの変更はない。正式版完成条件を増やさず、Codexが後で必要差分のみを選定できるようにする。

## 再現
[固定92件資料](ux315-406-review-handoff.md) の88入力（公開β314の固定資産＋#120基点 index `9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d`）をそのまま使用。新規の別出力先を指定する。

```sh
unshare -Urn python3 -I -B -O scripts/reproduce_ux315_410_review.py "$INPUT" "$NEW_OUTPUT"
unshare -Urn python3 -I -B -O tests/ux315_410_review_reproduction.py "$INPUT"
```

- manifest `scripts/ux315_410_review_manifest.json` SHA256 `78fbb8ee3391f2d792ace458f035c4d02434d96d35814ac82614e121e11646f3`。
- 88入力、96overlay毎のscript・中間結果・全99assetを照合。index `09ee18ef8c56401ac84a81f9e7f2156fd0dd1f15eb059bdb50d7bc5f5c6f2a05`、artifact `eb7e2dec55329848282e4d856849e73371f0876fc3eaf409c354e803725f3324`。
- -O正常1+拒否24、追加4個のoverlay改変も拒否。固定92＋407–410と99資産がbyte一致。入力不変、失敗出力・一時物なし、OS lo送受信0。旧manifest、旧runner・旧テストは維持。
- 同一artifactでUX410の新旧24、回帰36、exact Auth20/20が完了済み。今回は同じAuth試験を反復しない。

## 追加4件の選定案
- [407 日誌の入力ラベル](ux407-diary-field-labels.md) — 練習日・内容の可視labelと関連付け。親は閲覧のみ、コーチの既存訂正維持。
- [408 出欠カード](ux408-coach-attendance-cards.md) — 欠席と参加の色・人数・理由の読みやすさ、通常練習の未回答なし・合宿3列。
- [409 今日へ](ux409-today-jump-text.md) — 三役の文字拡大、44pxタップ、正確な日付移動。
- [410 保護者ホーム](ux410-parent-home-independent-reads.md) — 遅い休業取得で合同練習を待たせない、対象確認・通信総数・失効ガード維持。

## 統合の境界
**この99資産を正式候補へ一括コピーしない。** 過去のレビュー用中間物・延期Push、正式配信で使うoffline/モジュール不足に加え、[画像資産の監査](ux407-note-image-review-boundary.md) に示すnote画像クライアント・表示モジュールの旧版2つも含む。#125の51配信資産を基点として必要な差分のみ意味統合し、既存配信資産を維持する。実DB/RLS/Authメール/実iPhone/Android/実配信は別の最終確認が必要。端末Pushは1.1延期、アプリ内未読・Authメールは維持。

#125 head `34bde8e6fd511d048a27ff0b01ae9377b6983657`、CI12/12、#124 UX410 CI9/9。直近407–410の直接anchor重複は4overlay+stageにないが、既知の2行の競合（reset、team21.onchange/refresh21.onclick）と最終7moduleの扱いは[固定92件資料](ux315-406-review-handoff.md)通り。意味統合保証ではない。新規UI改善は96件のまま。公開β314、本番、正式候補、料金は未変更。

## UX410変更後の交差導線監査
同一のUX410 index/99資産で、β236（子選択→月謝・日誌・PB、同姓同名、未連携除外、対象外月謝、遅い応答とログアウト）、parent_home_holiday_partial（各チーム/両方503、拠点認可不足、再取得、真の空）、family_home_diary_partial（選手複数チーム一部/全失敗・再取得）、joint_family_269（通常曜日外合同、欠席→振替、翌週、兄弟切替）を320/125%・390/200%・Chromium/WebKitの28経路で検証。Chromium初回β236はPB見出し表示直後に非同期read fixtureをassertして失敗。元テストのassertは維持し、直前に正しい記録「4:45.00」の表示待ちを追加するラッパーのみで再確認。WebKit/Chromiumとも全経路合格、最終4process終了0、OSlo0。元テスト/候補asset不変。
