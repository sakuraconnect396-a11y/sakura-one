# β156 重複メニューと連絡カード整理（12/25 08:05 JST公開）
本人のスクリーンショット：記録の「競技記録・自己ベスト」「選手の練習日誌」「チームランキング」ボタンが直下の本体と重複。連絡のノート・投票の空状態・説明・更新が散在して読みにくい。選手・保護者を含め全画面を同基準で確認。

- 記録の同一ページへのジャンプ3項目を非表示化し、本当に開くdetailsを一箇所に。コーチのチーム選択を上に、練習日誌→競技記録・自己ベスト→チームランキングの実カード。選手育成・目標・体調のカードは自己ベスト登録/目標等の別機能を保持し説明を明確化。役割・兄弟切替・RLSは従来どおり。ホームのよく使うメニュー（別ページへの移動）は維持。
- 連絡の同一画面ジャンプメニューと「チームのお知らせへ」の重複を非表示。実チャットを先頭、通知・通知設定・チームノート・投票・旧チャット履歴を区分。通知は折りたたみから開ける。ノート・投票の見出しと更新ボタンをまとめ、別カード、空状態の0件数重複削減。未登録・取得不能・権限エラー・保存状態不明のメッセージは維持。全公開先0件ならフィルタを省略、絞込の結果空ならフィルタは維持。ノート0件時は画像接続確認を行わない（既存ノートがある場合は本文の先行表示＋画像確認を継続し、失敗表示を隠さない）。15枚添付/RLS/投票/旧履歴・既読・通知は維持。
- β155のHTMLとnote scriptに限定した差分。PWA workerは一切変更せず、ノートscriptは?v=156で更新。DB/実ユーザー行/通常本番/費用変更なし。写真アルバム別作業はまだ実βに未接続。

## 検証（架空Auth/REST+ローカル合成画像のみ）
`tests/beta156_unified_menus_browser.py` 320px/125% Chromium Headless Shell: coach/athlete/parent 全主要タブ、実カードのみ、役割・兄弟切替、空と1件のnote/poll/画像ready失敗、通知/設定開閉、ログアウト/横はみ出しなし PASS。以前のβ128「ジャンプボタンが見える」テストは意図的仕様変更のため本テストに置換。
- beta127 home actions全3、diary_calendar全3、beta155 roster locations PASS。
- beta153 gallery + note121 loopback fixture HTTP 全8ケース（認可、15枚、拡大、応答消失、画像ready非同期、ログアウト）PASS。
- parent_polls_beta89 全3役/65件、匿名・回答・締切・通信断 PASS（旧mockに現在のformer-archive読み取りを追加）。
- 直前album候補 head ba850a4 のGitHub CI全12成功（ubuntu-24.04修正確認）。

## 配信確認
- 対象は既存βSite、ver156（source 33c3775d04a10476ed3252399ff29747ad8a8644、deployment appgdep_6b2da53e2754819198801ebec74e2b16）公開成功。
- URL https://sakura-one-beta.sproutingchicory65.chatgpt.site/?v=156
- 配信HTMLは末尾Cloudflare edge挿入script以外sourceと一致・更新156表示、JS/SW byte exact。iPhone実機や実アカウントで未ログイン検証。
- source sha256 index fa1ec859780b6499f430b0db5047c2671d9f9d30617d6fd1e516d2e3494b72ad、team-notes-052.js f7ec8158dcba9c96b444d0ef40f48b6fc5934707d7114c408fd9a40bf5550898、sw 47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579。
- 再現: `python scripts/prepare_beta156_unified_menus_v1.py /path/to/exact-beta155-checkout`。
