# 正式版1.0 外部チーム統合候補 315

**公開保留。** #123（#120・#122を含む）を基点に #121 ec687f3 を統合したレビュー用候補。公開中のβ314は維持。ローカル確認用の生成物は更新315。315のSQLは隔離試験用で、本番適用不可。[引き継ぎ](external-team-315-integration-handoff.md)は統合前の記録。

## 導入と権限

- 初代管理者は登録だけでは無所属。運営担当が団体代表者から既知の別経路で委任を確認し、対象団体・確認日時・確認者を記録する。確認済みメールと本人のAuth UUIDを照合する provision_verified のみを運用入口とする。相違・利用停止・未確認なら中断。本人確認自体は自動化されていない。移行版では内部の provision への直接経路も点検する。
- 管理者は自チームの全拠点を管理。担当者はチームごとに招待を受け、現在割り当てられた範囲だけで指導する。他団体の所属は継承しない。再任には新しい招待を使い、前任時のリクエストを再利用しない。
- 振替の承認後は元日・振替先の雨天中止でも承認と出欠履歴を残す。中止後の出欠更新を拒否。未処理の申請は先に解決する。振替参加だけでは指導対象にならない。
- 日誌の練習本文と承認済み競技記録は各直近30件まで。体調などの専用欄は渡さない。練習本文に本人が書いた情報は見えるため、導入前に共有範囲を説明し同意を確認する。

## 架空環境での再現

空の出力先と検査済みの静的資産を用いる。外部サービス接続や実環境の設定ファイルは不要。

```sh
python3 -B scripts/stage_external_315.py "$STATIC" "$DIST"
npm run test:external-teams --prefix tests/reflection-052
bash tests/external_team_restore_315.sh "$GOTRUE_BINARY" "$PG_NODE_MODULE" "$POSTGREST_BINARY"
python3 -B scripts/check_beta_auth_release_v1.py "$DIST" --chromium "$SAKURA_TEST_CHROMIUM"
```

Linuxの名前空間、PG17、psycopg 3、GoTrue v2.177.0、Node 22とpg 8.16.3のモジュールディレクトリを使用。第3引数はPostgREST v12.2.12 Linux x86-64 static。省略時はREST試験をスキップ。画面試験は[314の手順](v1-314-local-regression.md)の配信先を統合候補に置換。外部チーム用の各ブラウザ試験も両エンジンで実施。別提案のbeta264_ranking_default_choiceは対象外。

- 選手15、コーチ3（管理者含む）、保護者14と別団体等の対照3。別クラスタへ復元し117表の行内容を照合。35人の再ログインでUUIDと本人識別情報の件数を確認。復元後に保護者同意、失効、アクセス範囲、ロールバックを再検査。
- GoTrueは自動メール確認。DB権限試験は実セッションIDを使って認証ロールを設定。既存の画面回帰試験は架空のAPI応答を使う。復元後のGoTrueトークンからPostgREST経由で名簿、日誌、記録、失効時の拒否を確認。下記の追加試験以外の通し操作、既存端末のセッション継続、実メール配送までは保証しない。
- 別の隔離試験ではGoTrueとメモリ内SMTP受信を使用。6桁・8桁で登録確認、復旧コード、別メール・再利用拒否、パスワード変更、PKCEリンクに合格。専用CIと許可済み試験メールへの実配送は別途必要。
- PG17で同時招待、承認、取消、権限失効、二重登録、古い編集の拒否を確認。端末・配信・本番スキーマの判定とは分ける。

## 公開前の順序と停止条件

1. 承認されたスキーマのみの資料と[移行手順](v1-migration-314.md)を照合し、関数所有者、権限、RLS、既存の重複・未処理振替を検査する。差分のみを版管理して隔離先で段階適用する。過去SQLの一括再実行、既存アカウントの作り直しは禁止。Auth UUID・所属・兄弟リンク・同意・出欠・支払履歴を維持し、旧画面との互換性と別団体拒否を確認する。
2. [端末票](v1-device-checklist.md)に沿い隔離HTTPSでiPhone SafariとAndroid Chromeの機種、OS、ビルド、役割、結果を記録。ホーム追加、更新、圏外再起動、再接続時の重複、ログアウト後の戻る操作、別人切替時のキャッシュ、文字拡大を確認。担当変更直後と別団体への切替も含める。
3. [認証ゲート](beta-auth-release-gate-20261226.md)の6桁・8桁CI、承認済み試験専用メールの期限切れ・再送・再利用拒否を確認。端末Pushの試験はVer.1.0の完成条件から除外し、Ver.1.1以降に行う。
4. 公開承認後に限り書込み停止時点を記録し、[バックアップ](v1-periodic-backup-314.md)でDB、Auth、権限定義、Storage実体と旧配信物を保全。暗号化しGit外に分離。復元検証ができない場合は進めない。団体別件数・関連ID・権限・認証の不一致が一つでもあれば停止。
5. [切り戻し](v1-rollback-runbook.md)では書込みを止め、互換性があれば旧配信物とワーカーを戻す。DB復旧が必要なら別環境で復元し、停止点以降の差分を保全・照合して承認後に切り替える。旧バックアップで稼働先を上書きしない。再ログインと三役の拒否試験を通してから再開する。

## 2026年12月31日の追加確認

公開保留。配信対象は変更していない。本番への接続は定義の読み取りのみ。[照合手順](v1-production-db-handoff.md)と[端末確認票](v1-device-checklist.md)を併用する。

| 検査 | 結果 |
| --- | --- |
| 本番PG 17.12 | 旧版16表137列の差分なし。旧版の16分類中15分類が一致。関数の実行権限が相違し、さらに通知トリガーが2件ある |
| 候補の前提 | check_beta_schema_052 で前提8項目と候補24項目が不足。check_beta_access_052 は61件で停止。未導入のものを含み、個別の不具合件数を意味しない。外部チーム用の public.external_*_315 関数は0件 |
| 隔離移行 | 本番と同じ関数権限の集計値を再現すると、update_attendance_time の直接実行権限が出欠履歴試験で不合格。隔離した移行先だけで PUBLIC、anon、authenticated から直接実行権限を外し、既存トリガー経由の履歴更新を確認。旧版バックアップの権限は維持 |
| 切り戻し | 0.40の途中失敗でロールバック。成功後にも旧版の別DB復元で元の行と定義を照合。0.52までの段階移行・復元と315の独立した復元に合格。本番から315への連続移行は未実証 |
| 画面とAPI | 復元後の架空アカウントを使い、管理者・担当コーチ・選手・保護者をChromiumとWebKitで確認。ログイン、役割別の取得、担当選手への指導コメントのDB保存、ログアウト。ブラウザのリクエストを隔離GoTrueとPostgRESTへ転送し、実際の応答を返す。外部ゲートウェイや実際のCORSは対象外 |
| 通知 | 送信処理15件、架空の通知許可、登録・解除、応答消失、ログアウトを検証。端末への実配送は未確認 |

旧版の通知トリガー notification_preference_check と enqueue_push_after_notification は、隔離先で名前とINSERT前後の起動条件だけを再現した。実際の配送処理は接続していない。移行時に二重配信や通知拒否の無視が起きないよう、導入済み処理と候補の共存可否を事前に確認する。隔離環境で不足していた coach_practice_exclusions_118 と diary_parent_grants の本人限定ポリシーも移行対象の照合に含める。試験SQLは本番に流用しない。

### 追加検証の再現

PG17のツールとPlaywrightの環境を使用。第4引数には仮想環境のPythonを指定する。起動スクリプトがネットワークを分離する。実データ・外部の接続設定は使わない。

```sh
export SAKURA_BETA_DIST="$DIST"
bash tests/external_team_restore_315.sh "$GOTRUE_BINARY" "$PG_NODE_MODULE" "$POSTGREST_BINARY" "$PLAYWRIGHT_PYTHON"
SAKURA_RECOVERY_BACKEND=local SAKURA_TEST_315_DRIFT=1 bash tests/run_release_recovery_040.sh catalog
```

### 実機の追加記録欄

検証専用HTTPSと架空アカウントだけで実施。公開中のサイトや既存会員は使用しない。未実施は空欄のまま残す。各端末で保護者から開始する。

| 項目 | iPhone Safari・ホーム追加後 | Android Chrome・ホーム追加後 |
| --- | --- | --- |
| 機種、OS、日時、候補識別子 | | |
| メール確認、復旧、旧コード再利用拒否 | | |
| 保護者の兄弟切替と非共有日誌の非表示 | | |
| 選手の共有状態、指導コメントの確認 | | |
| 担当コーチのチーム切替と再任前の権限拒否 | | |
| 承認後の雨天中止、承認・出欠履歴の保持 | | |
| 圏外起動、再接続、ログアウト後の戻る操作 | | |
| 端末Pushの許可・受信・タップ・解除（Ver.1.1以降、1.0対象外） | | |

メールアドレス、認証コード、通知先識別子、ログイン情報は記録しない。問題があれば役割・操作・時刻・現象だけを残す。

## 実DBバックアップの未完了項目

2026年12月31日にSupabase管理APIでプロジェクト識別子、状態、PostgreSQL版とカタログ定義だけを確認した。本番 `svpuclllwqcyqyvfsrse` とβ `ueyiqauadzsghsvwchhj` はどちらもPG17.12。管理APIには完全なアーカイブの取得・ダウンロード手段がない。SQL接続には管理者が持つDBパスワードが必要で、こちらでは保持していない。行データは参照していない。実データのバックアップも復元も未実施。

### 管理者PCで行うDB取得

この手順は管理者が自身の暗号化済み・非共有ストレージで実施する。既存DBパスワードはコマンド引数、環境変数、チャットへ書かず、Linuxの端末で隠れて入力する。DB読取り権限とPG17クライアントを確認してから以下を実行する。作成物は移行先へ復元する前の保全用であり、ロールSQLを本番に適用しない。

```sh
python3 -B scripts/backup_beta_owner_v1.py /private/encrypted/sakura \
  --project production --ca /private/ca.crt --prompt
```

Session poolerを使う場合、同じコマンドへ `--host` とConnect画面で確認した実際のSession poolerホストだけを足す。スクリプトはTLS証明書検証、read-only、PG17、DB名を検査してPG custom-format全体とパスワードなしロール定義のハッシュを出す。取得日時、成否、ローカル照合の結果だけを共有し、メールや認証情報、ダンプ、ロール定義をチャットやGitに載せない。

### 完全バックアップと復元の合格条件

SupabaseのDBダンプにはStorageのファイル本体が含まれない。Auth・Storageに加えたスキーマ差分、外部Auth/SMTP/Redirect設定、環境変数、鍵、Vault秘密情報もこのダンプだけでは復元できない。Storageの全バケット実体を、権限者が暗号化済みの別領域へ個別保全し、バケット別件数・サイズ・ハッシュを照合する。Authとメール設定は秘密値をチャットへ出さず管理者が設定画面で保全し、同等の隔離先で再構成する。

[既存復元手順](v1-migration-314.md)に沿い、PG17の別クラスタにDBと必要なロール・拡張を復元する。Auth UUIDとアカウント件数、所属、親子関係、全チームの日誌・競技記録・出欠・月謝・通知、Storage全オブジェクトを別の管理者用照合表で比較する。特に親子・兄弟の対応、日誌共有、月謝の合計、通知対象、古い会員の参照切れを検査する。本番Authに再ログインしない。隔離専用アカウントでログインと失効を確認する。完全なファイル実体または復元後の一項目でも不一致なら移行しない。

**保全前提** チャッピーまたは管理者が書込み・ジョブ停止の方法と保全時刻を決める。停止時間調整、本番差分の適用、本番向け切替、正式公開はいずれも別の明示承認後に限定する。

### 2026年12月31日 追加照合

- Supabase管理APIのPG17.12表示と、DBカタログのPG17を確認。旧版16表・137列は `137|[]` で一致。旧版の定義フィンガープリントは前回と同じで、`function_access` だけ不一致（ハッシュ `bf0ef0fe…`）。差分は `update_attendance_time()` を `anon` と `authenticated` が直接実行できる点。関数はトリガー用途だが、付与の由来・必要性は未確定なので権限変更をしない。
- `notifications` の既存トリガー `notification_preference_check` と `enqueue_push_after_notification` は有効。関数定義ハッシュは前回照合結果と同一。315関数は引き続き0件。既存通知処理と315の実行共存は本番未検証で、書き込みを伴う試験を本番で行わない。
- バックアップ補助スクリプトの接続先選択と認証入力は架空資格情報で試験。合成テーブルのPG17ダンプを別クラスタへ復元するローカル試験も合格。Supabaseの実データ取得・全Storageファイルの保全・本番と同じAuth設定を用いた復元は未実施。実DBバックアップの完了とは扱わない。

### 2026年12月31日 実データ保全の準備

- 管理者から受け取った `prod-ca-2021.crt` をDownloadsからGit外のWindows AppData内専用フォルダへ移動。フォルダと証明書は本人およびSYSTEMのみ許可する保護ACLを確認。CA期限2031年4月。CAは公開証明書で、DBパスワードは含まない。
- `scripts/backup_production_owner_v1.py` は、本番DBをIPv4対応のshared Session Pooler・5432・TLS `verify-full`・read-onlyで接続し、PG17 `pg_dump` とパスワードなしロール定義をGPG AES-256へ直接ストリームする。平文ダンプはディスクへ作らない。暗号化パスフレーズ（20文字以上）とDBパスワードは端末の隠しプロンプトで入力し、共有しない。DBアーカイブは `pg_restore --list` まで自動検証する。Pooler indexはプロジェクトごとに異なるため、DashboardのConnectから実際のhostnameを指定する。
- 認証開始前にhostname、port、`postgres.<project-ref>` user、TLS方式、read-only状態をパスワードなしで表示する。PGPASSFILEはメモリ上0600で、パスワード内の `:` と `\` をlibpq規則でエスケープする。
- 直接接続の `Network is unreachable` に対して、本番バックアップはSession Pooler以外を拒否するよう変更。`aws-<index>-ap-northeast-1.pooler.supabase.com` 形式、`postgres.<project-ref>` ユーザー、5432、Supabase CAの完全検証をテスト。正確なindex付きhostnameは管理APIに含まれず、DashboardのConnect欄だけが参照元。プロジェクト設定は変更しない。
- 保存先はGit外の `~/.local/share/sakura-one-private`（所有者のみアクセス、0700）。外側のSHA-256は破損検出用。GPGパスフレーズを別の安全な場所に保管し、紛失時には復号できない。
- 合成PG17ダンプの暗号化・復号検証と隔離復元は合格。実DBのバックアップは管理者による2つの隠し入力後、Storage実体・Auth設定・本番と同じ内容の隔離復元はその後も未完了。BitLocker状態は当作業権限で確認できず、復元データをディスクに置く前に管理者PCで暗号化状態を確認する。費用のかかるPITRやプラン変更は行わない。

所有者PCでの取得コマンド（DBパスワードは含めない）:

```sh
install -d -m 700 ~/.local/share/sakura-one-private
python3 -B scripts/backup_production_owner_v1.py \
  --output ~/.local/share/sakura-one-private \
  --ca '/mnt/c/Users/<Windowsユーザー名>/AppData/Local/SAKURA-ONE/private/prod-ca-2021.crt' \
  --host '<Connect画面のSession Pooler hostname>'
```

実行時は新しい暗号化パスフレーズ（20文字以上）と本番DBパスワードをそれぞれ非表示プロンプトに入力する。ログ、コマンド引数、チャット、Gitへ書かない。ここで作るのは暗号化済みDBアーカイブとパスワードなしロール定義のみで、Storageのファイル本文・Auth/SMTP/Redirect設定・Vaultの復号鍵は含まれない。

### 2026年12月31日 Pooler TLSの確認

- 本番共有Session Poolerへ `psql` で接続。クライアント側は `sslmode=verify-full` で証明書検証に成功し、`\\conninfo` はTLS 1.3を報告。読み取り専用トランザクションでPG17を確認。
- 同じセッションの `pg_stat_ssl.ssl` は `false`。Supabase公式説明によるとこれはPoolerからPostgresへのバックエンド接続を表し、SSL強制が無効ならこの区間は非TLSとなる。両区間のTLSを確認するまで実バックアップを開始しない。
- Ubuntuからの直接接続は以前 `Network is unreachable` で失敗。IPv6経路も利用できず、追加費用を伴うIPv4オプションは有効化しない。
- SSL強制の有効化は本番DBを再起動し、全クライアントを切断する可能性があるため、所有者が影響を確認して明示的に実施する。バックアップスクリプトはPostgres側 `ssl=true` を事前条件として拒否するよう更新。

### 2026年12月31日 暗号化ダンプの検査

- 最初の実DB取得は、GPG終了コード2・pg_restore --list終了コード0で事前検査停止。ダンプ後の検証が失敗し、restore-list側の早期EOFでGPG出力がBroken pipeになったことを確認。
- /dev/shm のPG17一時クラスタで架空25MBのカスタムダンプを再現。GPG診断はBroken pipe。pg_restoreがTOCを読んで先に終了し、復号ストリーム全体が消費されない経路だった。
- 検証処理はpg_restoreが入力を閉じた後も復号ストリームをEOFまで排出し、GPGの完全復号・認証とpg_restoreの終了状態を両方検査。平文ファイルを作らない。失敗した新規アーカイブはその実行内で除去する。
- 合成PG17 25MBの暗号化から復号・restore-listまで合格。失敗した最初の所有者専用GPGファイルは未検証扱いで保管。平文ダンプ・ロール定義・Manifestは作成されていない。
- 次の実行でロール定義のGPG暗号化が失敗。DBアーカイブ検証で消費済みの匿名パスフレーズFDを次の暗号化で巻き戻していないことが原因。各GPG暗号化の直前にFDを先頭へ戻し、同一FDでの連続暗号化を合成テスト。DB・roles-only双方の暗号化と復号検証に合格。
## iPhone実機からの報告と通知の判定

既存β314でホーム画面追加、単独起動、機内モードでの案内表示、再接続後の復帰を確認。実機確認サイトの静的資産39件を照合済み。その後、315候補から端末Push設定と受信表示を除外したため、旧版での実機結果を流用しない。外部チーム機能を含む315の入口は未配信のため、上の315専用記録欄には転記しない。

再設定メールを受信し、8桁のコード確認後に新しいパスワード欄まで進んだ。必須入力の警告があり、本人の希望で変更せず、従来のパスワードでコーチ画面に再ログインできた。隔離WebKitとChromiumでは、ログイン用の欄だけに入力した場合、新しいパスワード欄の未入力で送信を止める。新しい欄への手入力では架空の変更要求が1回、中断では0回。実機での警告原因は未確定。本人のパスワードを変更する検証は行わない。

端末は本人の希望で通知ONのまま。実在会員を含むチームからは試験送信しない。送信者本人は配信対象外。別のアドレスがあっても実在チームへ新規招待しない。

### 再現手順

旧版での履歴。端末Pushを除外した更新315では実行しない。旧版では既存の復元試験の第5引数に `--push` を指定する。外部通信のない架空クラスタに限って通知の設定を有効にし、架空保護者からの個別返信をGoTrue認証済みのPostgREST経由で行う。宛先は元のコーチのみ。登録前の投稿、同じ返信の再試行、送信直前の既読・端末無効化・セッション失効、通知OFF後の返信を確認する。DBが許可した場合のみ、送信処理と同じ固定メッセージをChromiumに直接投入し、通知文に個人情報が含まれないことを確認する。外部配信事業者への送信や実機受信は含まない。

```sh
export SAKURA_BETA_DIST="$DIST"
bash tests/external_team_restore_315.sh "$GOTRUE_BINARY" "$PG_NODE_MODULE" "$POSTGREST_BINARY" "$PLAYWRIGHT_PYTHON" --push
for engine in webkit chromium; do
  SAKURA_TEST_ENGINE=$engine "$PLAYWRIGHT_PYTHON" tests/recovery_otp_ui_candidate_browser.py "$DIST" --mobile-input-only
done
```

実受信は、実在会員のいない試験専用チームと架空アカウント2件を用意できたときに確認する。コーチが送った架空連絡に保護者が個別返信し、アプリ終了中のiPhoneで通知文とタップ先を確認する。試験端末の新しい通知登録だけが対象であることを確認できなければ送信しない。

## 2026年12月31日 実バックアップ復元とAuth認証の追記

- 管理者が暗号化DB/rolesアーカイブを所有者管理の隔離PG17環境に復元し、画面に `Isolated PostgreSQL 17 restore: PASS` と表示されたと報告。復元処理後に `/dev/shm` の一時クラスタ・TOCディレクトリが残っていないこと、WSLの `/dev/sdc`（2 GiB）swapが再有効化されていることを確認。既存アーカイブのSHA256SUMSはDB・rolesとも一致。本番設定変更なし。
- 本番の `vault.secrets` はSELECTの件数のみ0行と確認。Vault root keyや復号ビューは読み込んでいないため、復元アーカイブのVault復号は未検証。現状の行数結果を復元アーカイブの内容と同一とは扱わない。
- Auth config GETはHTTP 401。トークンが一覧にあることは確認されたが、API認証成功は未確認。スクリプトのGET URL・project ref・Bearer方式・権限要件を照合し、scoped PATをローカル検査、401/403または通信失敗時は暗号化パスフレーズを尋ねずに終了する順序へ変更。トークン値の再入力はまだ求めていない。
- 実Auth/SMTP設定アーカイブは未作成。架空設定で暗号化・SHA256・復号一致、PAT形式・401/403時の停止順、GETヘッダーを含むローカルテスト6/6合格。
- commit `66c9496` のGitHub Actions 11/11成功。正式公開と本番変更は引き続き保留。iPhone端末でのPush受信・タップ遷移も未確認。

## 2026年12月31日 Ver.1.0 Push範囲の決定

所有者指示により、端末へのPush通知はVer.1.1以降へ延期し、Ver.1.0の完成条件から除外する。既存コード・テーブル・購読・キュー・Edge Functionは削除しない。アプリ内通知と未読表示、日次リマインダー、GoTrueの登録・確認・復旧メールは維持する。

- 候補 `sw.js` に `PUSH_ENABLED=false` のガードを追加し、受信Pushイベントでは通知UIを表示しない。handler自体は保持する。Service Worker cache versionを更新し、旧キャッシュが残らないようにする。
- `index.html` にPush許可要求や新規Push購読コードはない。ログアウト時の自分の購読解除処理は残す。
- アプリ内通知の取得・未読表示とGoTrue登録メールの経路を変更しない。`notification_preference_check` は通知行の条件処理なので無効化対象に含めない。
- 読み取り専用で確認した本番の既存経路は、`enqueue_push_after_notification` が有効で通知をPush配送キューへ登録し、`sakura-one-push-maintenance` が有効で5分ごとに `recover_push_deliveries` を実行、`send-push` Edge FunctionがACTIVE。`sakura-one-daily-reminders` は別の有効ジョブ。
- Service Workerのガードだけではサーバー側送信を止めない。公開前の所有者承認後に、キューや履歴を削除せず、Push enqueue triggerとPush maintenance jobだけを停止する可逆手順を準備し、全送信呼出元と処理中配送の停止を確認する。日次リマインダー、通知行、未読状態、認証メールは変更しない。`send-push`を含む直接呼出元が残る場合は、Pushを完全停止できたと判定せず、停止方法を承認前に確定する。
- 本番変更は未実施。既存の保留キューの内容・送信先を読んだり削除したりしていない。安全な停止後も購読・配送履歴は保全し、Ver.1.1の再開判断まで保持する。

候補CIでは、Service Workerにhandlerが残ること、受信イベントで通知表示を呼ばないこと、アプリ内未読表示とAuth登録メール経路を保つことを合成テストする。Push実配送、iPhone通知、バックエンドの本番停止はこのテストの合格範囲に含めない。

## 2026年12月31日 Auth config GETの再調査

- Supabase現行仕様を照合。scoped PATの `sbp_fc` prefix、`Authorization: Bearer <PAT>`、`GET /v1/projects/{ref}/config/auth` は正しい。対象は `svpuclllwqcyqyvfsrse`。このGETに必要なのは `Auth config: Read only`（API識別子 `auth_config_read`）。PATはManagement APIに正式対応。
- 現行仕様では認証失敗はHTTP 401、アクセス許可不足はHTTP 403。利用者は保存済みの `sbp_fc` tokenで再度401を確認したと報告。token値の誤り・未完コピー・期限切れ・失効・別アカウント等のどれかは、token自体へアクセスしない限り識別不能。scope不足だけで説明せず、権限の拡大や再発行も要求しない。
- 既存スクリプトは正しいendpointへBearer GETし、認証後にだけ暗号化パスフレーズを要求する。HTTPエラー本文を捨てていたため、修正版はAPIのcode、許可リストに合うmissing_permissions、request-idだけ表示し、message/body・tokenは表示しない。実tokenでの追加リクエストはしていない。
- 合成の認証順序・Bearer・401/403停止・秘密本文を出さない診断の7テストに合格。ユーザーの値は保存・記録していない。
- 代替案はDashboardから目視できる非秘密のAuth/SMTP項目を所有者専用の暗号化メモに保存し、SMTPパスワードは既存のメール事業者保管庫またはパスワード管理庫から別途保全すること。Dashboardで秘密値を再表示できない場合、メールパスワードを再設定せず完全保全済みとは扱わない。これではAPI GETと同等の完全なAuth configアーカイブにならない。
- 参照: [Supabase Auth config GET](https://supabase.com/docs/reference/api/v1-get-auth-service-config)、[PATと権限対応表](https://supabase.com/docs/guides/platform/personal-access-tokens)、[Scoped PAT GA](https://supabase.com/changelog/scoped-personal-access-tokens-ga)

## 更新315の生成物と通知の判定

`scripts/stage_external_315.py` は従来のβ314静的資産をハッシュ照合後、4つの変更を統合し、端末Push設定、購読、投稿後の送信呼出し、Workerの受信表示を取り除く。連絡タブ・未読・認証メール・ログアウト時の端末通知消去と購読解除は維持する。Workerは既存の専用プレフィックスに限って古いキャッシュを削除し、動的な応答をキャッシュしない。アイコンとmanifestは変更しない。

- 生成物51件。index SHA256 `a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0`。認証ゲートのartifact SHA256 `95f211ad5f72cce80ca29723592c6a46d9fd39fa85f3fe82902d0a51e4e10d72`。
- この生成物でChromium・WebKitの認証ゲート、三役の通知展開と既読・ログアウト、別チームの未読と下書き、オフライン・再接続を確認。Workerのオフライン試験は許可オリジンをループバックへ差し替えた。実機試験、実メール、配信は未実施。接続先がβのため単独で端末へ配布しない。
- 本番の読み取り照会時はPush購読とキューがともに0件。DB関数・cron・トリガー引数に送信先の直接記述は見つからなかった。動的な呼出しや外部ジョブの不存在は未証明。送信停止済みとは扱わない。
- 隔離PG17.12で模擬の通知設定・キューと実行無効のpg_cronジョブを使用し、Push登録トリガーと保守ジョブだけの停止、途中取消、復帰を確認。三役本人の既読、他人・別チームによる既読拒否、通知拒否、履歴保持、日次リマインダーの有効フラグを確認した。実配送・実cronの起動、本番への適用は行っていない。
- 同一生成物で隔離復元先のGoTrue・PostgRESTへ接続。Chromium・WebKitで担当コーチ、管理者コーチ、選手、保護者のログイン・ログアウトを確認。管理者コーチ・選手・保護者の連絡タブで通知API成功と端末Push設定欄の不在を確認。ノート画像Edge Functionの利用可否確認だけは無効の模擬応答を使用した。
