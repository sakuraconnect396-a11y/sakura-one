# β220 競技記録の登録状況を再確認
β219公開 source 566e5a35570a467d8a4ae329090dfd666c674196 / HTML SHA 23a3d200263dce4307e02f8cddba19b8113afd20033aec54b2d116bc4b7377e6 を起点。応答喪失後の初回読み戻しで未検出だと、再確認ボタンが消え「同じ内容で登録する」しか残らない挙動を架空で再現。
未検出後も「登録状況を確認する」を表示し、時間を置いた読み戻しを選べるようにする。登録先・ID・入力ロック・既存の重複制約とエラー・明示的同内容再試行は変更しない。再確認で未検出は登録失敗の断定ではなく、読み戻しのみでPOSTしない。誤ID/通信失敗は確認待ち。対象チーム再選択時も確認ボタンにフォーカス。承認・風・単位・PB・親閲覧制限・既存データ、API/DBは変更なし。実日誌/競技記録/API認証/実端末の操作なし。
tests/beta220_competition_receipt_retry_browser.py：Chrome131 baseline と candidate、WPE WebKit26.5 candidate 320px125%、架空通信断→未検出→再確認→誤ID→遅れて可視化、ホームの対象チーム、再送なし、明示同一ID/payloadの再試行・logout。β203/191/145/competition_record_cards Chrome回帰（選手・親・コーチ）、JS構文。実Auth/実機/実通知は未検証。
