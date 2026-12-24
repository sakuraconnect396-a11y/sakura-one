# β94 コーチ・選手・保護者の個別通知（12/24 02:15回）

ホーム／連絡の既存「お知らせ」を全役割で「あなた宛ての通知」に統一。チーム全体のノートとは別。既存の保護者向けチームお知らせジャンプとノート・投票・チャットを維持。日本時間の日時、50件ずつ・51件目lookahead、同時刻IDの安定キー（マイクロ秒まで比較）、未読だけ表示、実際に表示中の未読数、長文の折りたたみ、追加先頭に焦点。50件ちょうどで次ページなし。既存user_idのRLSとmark_notification_readだけ使用。selectにuser_id追加、行の現在ログインとの一致・ID・日時・重複・順序・次ページ先頭照合。不正、空の予告済み次ページ、403/503で旧一覧をクリアして明示再取得（エラーの生レスポンスを表示しない）。

既読更新後も対象ID/user_idの読取結果で確認してから表示更新。過去のページから更新して通信が切れた場合、読み直し時にトップ50件に含まれない未確認IDのみ照会し、既読時刻が見えた場合に解除。自動再送・別アカウントの変更はなし。更新成功時はそのページの表示と絞り込み・焦点を保持。別タブ・ログアウト・同じfixture tokenによる再ログイン・遅延応答・同じログインでの未確認ID保持、異なるuser_idの返却拒否。プッシュ配信・通知生成・RLS・DBデータ・実メールは変更しない。

実β93 index SHA256 3d27062cfc6abe024d5cb392846b949e278f1acf5daf0a95d2ac9ba6a89e971c から限定差分 docs/beta94-notification-inbox.patch SHA256 ae1afe589058fb9f7662de81829bda09dfa175fbafcf2185388c56f3f63d5d15（元SHA厳密一致後 git apply --unidiff-zero）。β94 index SHA256 682f3d64eb784d16c649ab104f1c83f73cb38cfab72f767e6726ae214379287f、parent-inbox-v1.mjs SHA256 599f1cafb0255bd2aea363e8254c6e80d65bf8cce3d49bea4275aa1991e6b378。新規 demo-notification-inbox-v1.html をdistへ（SHA256 ce297813b71d6fc669992f1c6b8be168a4a65af681a77cc7cdc28156adb2f0c3）。通常公開は変更しない。

tests/parent_inbox_beta87_browser.py（元β87回帰を3ロールに拡張）：架空Auth/RESTで105件/50→100→105件、同時刻マイクロ秒・ID、追加焦点/未読絞込み/長文/JST/誤scope・重複・逆順・不正時刻・空の次ページ・403/503、過去通知の未知既読・同一ID読取確認・不正user_id拒否、遅延確定・タブ・ログアウト/再ログイン、3ロール、320px/125%。実β・repo・月謝隔離版。旧親通知＆親お知らせ/架空デモ、全3ロール架空操作デモ、training_planner、reflection source-only/隔離βbuild、月謝7操作回帰。実Auth/DB/RLS/実機・WebKit未検証。
