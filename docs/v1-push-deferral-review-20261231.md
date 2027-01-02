# Codex引継ぎ・Ver.1.0端末Push延期の配信物確認（2026-12-31）

モコ独立UXの変更ではなく、正式候補 #125 の読取監査。所有者決定済みの端末Push延期を、既存機能の完成条件を増やさず実配信候補に反映できているか確認した。アプリ内通知・未読・日次リマインダー・登録/復旧メールは延期対象ではない。

## 確認対象

- #125 `354606bb8d4e8c7a6e327cf04e9290134132dc05`（CI 11/11 を直接確認）。
- 従来の #120/#123 と同じ公開β314静的入力48件を `scripts/v1_rc314.sha256` と全件照合。offline.html は配信URLの応答が空だったため、同じ固定sw.jsに埋め込まれた公開オフラインHTMLを抽出し、manifestとSHA256一致を確認。
- #125自身の `scripts/stage_external_315.py` でOSネットワーク隔離内に正式候補を生成。4 overlay・依存グラフ検査成功。index SHA256 `686d730826b0f83dbd5b8c5478e20172dbe32d704952a2d55f862ba37766d1cf`。
- 実配信・本番・実データ・アカウント・購読・送信・設定変更なし。

## 再現結果

`tests/push_deferred_v1.py` はリポジトリ直下のsw.js/index.htmlに対して合格する。一方で配信候補生成の `stage_v1_rc240.py` は固定manifestのβ314 sw.jsとchat-push-settings-216.mjsをそのままコピーし、`stage_external_315.py` は4個の外部導入overlayのみを適用する。

同一の架空Push payload `{kind:"sakura-chat-new"}` をNode vm内の登録済Push handlerに渡し、通知表示呼出を計数。fetch禁止、ネットワーク隔離・ローカルのみ。

| 対象 | showNotification | waitUntil |
| --- | ---: | ---: |
| #125 リポジトリ直下 sw.js（延期フラグあり） | 0 | 0 |
| #125 生成済み配信候補 sw.js（manifest固定） | 1 | 1 |

生成済sw.js SHA256 `47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579` は旧β314と同一。実端末への通知送信は行っておらず、実配送が発生したとは主張しない。さらに生成済indexの案内「通知設定でこの端末の通知をONにしてください」と連絡画面の `chatPushPanelV1`、動的import先の `chat-push-settings-216.mjs`（SHA256 `56d70245bc8806ab0b6e0cd70340bd6c32ccd752e539cfd356b230388824b817`）が残り、モジュールには許可要求・新規購読コードがある。静的確認であり、実端末で設定が押せたかは未確認。

## Codex統合時の依頼

1. 固定β314を変更せず、正式候補のstage処理にレビュー済みの延期overlayを加える。実際の出力sw.jsでPush表示呼出0を確認し、既存のオフライン動作を維持する。開発用sw.jsの全面置換は避ける。
2. 共有3役の端末Push案内と設定入口を延期方針に合わせる。新規許可・購読への導線を出さず、アプリ内新着・既読・Authメール・既存状態は維持する。既存の購読・データ・配信履歴を削除しない。
3. CIはリポジトリ直下だけでなく、正確な生成済み候補に対して延期条件を確認する。既存のAuth/オフライン検証と配信資産照合を再利用する。
4. バックエンドの可逆な停止はCodexの既存手順と所有者承認に従う。実端末Push配信はVer.1.0の完成条件に戻さない。

今回、#125、main、公開β、DB、実通知の変更はしていない。#124の独立UX46件も不変。この資料は既存の方針との配信物差分を確実に伝えるものであり、新機能の要件・追加の公開承認ではない。

## 2027-01-01 00:15 JST 再確認：以前の配信物差分は解消

Codex #125 `3fcbcb6e17da38e85e46286b872fcee0211a957a` (GitHub Actions 11/11) の **新しいstage差分** を対象に独立した隔離検証を行った。上記21:45の未解消判定を更新する。今回の修正者はCodexで、モコによる追加UX修正ではない。

- 固定β314の48資産をmanifest全件照合。offline.htmlは固定sw.js内の文字列をJSONとして復元、SHA一致。旧入力は変更せず、#125自身の `scripts/stage_external_315.py` で生成、依存グラフ検査合格。実際の出力51ファイル、index SHA256 `a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0`、sw.js SHA256 `1d80deef335c4c81127d93c9ba84cf8b70b75c88a638fca17ae60f688749cb22`。
- 同じ合成PushのNode VM比較: 固定β314はshowNotification/waitUntil各1、生成315はpush handlerなし・各0。install/activate/fetch/notificationclickは保持。オフライン合成fetch拒否時のHTML SHA256は両方 `34e0666bccce9441028372a467f7fcff85b7e591d4211f34b17772e5e6566cc8`、Cache-Control no-store。旧通知クリックは両方同じ同一originのindex.html#noticesへ遷移、close 1。実端末送信なし。
- 3端末Push用module（設定／sender setup／trigger）・端末Push設定入口・許可要求が生成物から除かれていることをstage自身の検査で確認。既存データ削除やbackend停止は未実施。
- `tests/beta307_read_notice_browser.py /tmp/stage315`: Chromium/WebKit各19経路合格。3役×320px/125%・390px/200%、本文を開いた通知・チャットだけ既読、応答不明時の再照会、未確認時未読維持・再送なし、無関係な既読なし、logout、初期設定案内。
- 旧 `parent_inbox_beta87_browser.py` は同じ既読書込回数の旧期待値（行98）で固定β314と新315の両エンジンが共に停止。旧版固有の期待値を最新の合格試験として数えず、315固有の新規退行とも断定しない。
- 50件UXの現状（#124 `cd911b782be326735b289db1db77efbbd2c15b65`、UX364 hash固定）と共通#120を基点に比較: UX215行ハンク／315側44ハンク。直接同一行への変更はresetの1箇所のみ。統合時は `goalPendingUx332.clear()`、`standardReviewPendingUx356.clear()`、`closeCoachInviteJoin315()`、招待非表示、`resetScopedCoach315()` を全て保持する。**315が削除した端末Push UI用 `closeChatPushV1();chatPushDeviceV1=null;` は復活させない。** 意味的な統合・配信は行っていない。
- OSネットワーク隔離内（loのみ、送受信0）で実施。対外メール、実DB、実ユーザー、実端末、公開β314、#125、mainは変更せず。端末Pushの実配送は既決定の通り1.1以降であり、1.0の完成条件に戻さない。
- 生成315の**正確な51資産**に対して `scripts/check_beta_auth_release_v1.py` を実行しChromium/WebKit各10、計20グループ合格。6/8桁認証、招待/readback、復旧を含む既存ゲート。artifact_sha256 `95f211ad5f72cce80ca29723592c6a46d9fd39fa85f3fe82902d0a51e4e10d72`。架空検証であり実SMTP・実端末・実DB移行の証明ではない。
