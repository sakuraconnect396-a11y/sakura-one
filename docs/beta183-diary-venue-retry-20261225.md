# β183 練習日誌の拠点選択・通信復旧
- 公開β182 source 75417ccee95323e81e3ebec18030dd5fc66cdf43、HTML SHA256 68b79bc85c952fd002b82c9e86f2d36b3ed326b3e7d1b2ec5379fcf64c25c072 で、練習拠点一覧の初回GETが503になると合宿等の固定選択肢しか表示できず、その場で一覧を再取得できないことを架空再現。
- 新規/過去日誌両方の「拠点一覧を再取得」を追加。入力済み日誌・距離・固定選択/既存拠点を保持。正常な一覧だけ更新、重複ID/不正型/予約プレフィックスの応答は描画前拒否。現在選択中の過去の停止拠点は「現在の一覧外」として残し、新規に選び直す選択肢にはしない。既存IDの非変更は維持。従来の任意項目は任意のまま。coach拠点更新通知は古いGETを無効にし、logout/切断フォーム/認証変更後の遅延応答は破棄。日誌保存/権限/ランキング集計/API/SQL変更なし。
- 実βcatalogのread-only確認: validate_training_log_location fingerprint 76a4afe1e8ca00f03dc3ce96240910a2。旧location_id/team_idの不変を許可し、新規または変更された拠点のみ同teamかつactive必須。実選手・拠点行を読まず変更なし。
- テスト `tests/beta183_diary_venue_retry_browser.py <dist> [--baseline]`: 架空Auth/RESTのみ、Chromium 131 / Linux WPE WebKit 26.5 双方320px/125%合格。初回失敗・重複応答からの再取得、本文/6km/合宿選択保持、架空B拠点IDを正確保存、合宿の固定ラベルはlocation_id=NULLと本文のマーカー保存、過去の停止拠点ID維持/権限403/再取得/本文訂正、logout遅延/保護者read-only。β182 metric、β181 ACK、β170月履歴3role、β168時間帯のChromium回帰合格。
- exact base限定 `python scripts/prepare_beta183_diary_venue_retry_v1.py /path/to/dist/index.html`。候補HTML SHA256 ab5d4996697990130bd247ca69184e25c581c070ad2a83d1188c8e56eccbcf07。物理iPhone/実Auth/実データ保存は未検証、通常版と実DB変更なし。
