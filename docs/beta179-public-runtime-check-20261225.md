# β179 公開実行資産の整合性チェック

2026-12-25 15:19 JST。実β179のcheckout source `320110edafea91ad1ca00446d96a2e6c1e678124` から、実行HTMLのスクリプト・静的参照・動的import・依存import、manifestのicons、workerとofflineを辿った公開runtime graphを検証。公開デモや未使用旧moduleは対象外。ログイン・API・実データ・署名付きURL・秘密情報に触れない。ベータ固定origin内の公開GETだけ。

- 38資産・3,518,748 bytes。HTML、JS/MJS、CSS、ロゴ/アイコン、manifest、worker、offlineすべて公開HTTP200、適切なMIME、checkout byte一致（HTMLのCloudflare bootstrapのみ正規表現で除去）。JS/HTML等のcache revalidation確認、`team-notes-176.js?v=176` の実参照queryも一致。
- `chat-scoped-rehearsal-v1.mjs` と `drafts/chat-contact-integration-v1.mjs` は明示的loopback/rehearsalフラグ限定のため意図的に非公開。現行liveガードと条件を確認し、通常経路に含めない。
- 依存module `parent-fees-173.mjs` を除いた隔離コピーでも確認し、graphチェックが欠損を拒否することを再現。
- 検証結果リスト: `docs/beta179-public-runtime-assets-20261225.json`。再現コマンド: `python scripts/check_beta_public_assets_v1.py /path/to/current/beta/dist 179`。`--list` でネットワークを使わず依存を表示。公開版・通常版・DBに変更なし。新しい意味のある再現bugはなし。

試験運用直前の安定維持のためβ179を維持。実保護者の正ログイン/子供範囲、実iPhoneの通知音と機内モード、PCバックアップは別途実確認が必要。
