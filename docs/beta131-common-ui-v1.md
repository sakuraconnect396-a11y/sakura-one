# Beta 131 — role-aware labels and shared UI
Base Site ea9e968c970659082d27225921c5b7967ee40f89 (130). Reproducible script and zero-context patch change dist/index.html and dist/sw.js only.
- Keep signed-in success status available to assistive tech but visually unobtrusive after full membership load; errors/logout remain visible. Shared-device instruction lives under Other/account settings.
- Role-labelled teams, account and invitation headings, schedule/records role headings, focused controls, small-screen sizing.
- Coach, athlete and parent record section titles reflect roles. Ordinary development athlete picker filters to own user or actively linked children, additionally to existing RLS; coach and permitted staff workspaces remain.
- No production, migration, billing/payment, real-user data or permissions changes. No physical device testing. Browser tests use synthetic Auth/REST.
- Verified exact candidate: beta131 three-role tabs at 320px/125%, login failure/logout, linked sibling and malicious extra selection exclusion, beta127 home, beta128 records, beta129 parent fees, staff visibility (7 roles), parent invitation access, competition cards (3 roles and demo).
- Site index SHA256 027d1d7c02314d10d2715301d37be580ea0748dfa4f1eba02fc7bfb53dd8bc09; SW 089dbfb5093471197996a5a77452781e5ec84c26e2c1c8fdb0cf64009fcfc363.
- Existing push connection, legacy ranking guard and historical-record server connection remain separate release gates.
