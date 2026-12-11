# SAKURA ONE — Codex instructions

Read SAKURA_ONE_SPEC.md before editing. Japanese mobile-first athletics club management PWA, intended for nationwide commercial use. Preserve existing UI, branding and agreed workflows. Owner works mainly on iPhone and prefers simple Japanese instructions and minimal upload steps.

- Inspect current repository and deployed version first; do not overwrite newer changes with an older prototype. GitHub Pages is the current host; Supabase is the backend. Work in a branch and propose a PR; do not deploy or mutate production database without owner approval.
- Treat all existing schema descriptions as reported, not authoritative. Obtain a schema-only dump or read-only catalog inspection before writing migrations. Version migrations in git; never blindly rerun historical SQL. Do not use real children's data in tests.
- Enforce authorization in database RLS/RPC, not UI role switching. Never put service-role keys, passwords, VAPID private keys or worker secrets in browser code, git, logs or docs. Public publishable key may be used in browser. Do not sync localStorage wholesale. Separate demo from authenticated data, clear private state on logout and avoid caching private responses.
- Test with independent coach, athlete, parent, unrelated team and anonymous accounts; include negative tests and revoked membership. Do not claim success from syntax checks alone. Report what was actually tested and what remains blocked.
- Preserve PWA icons unless changed; update visible version and service worker cache consistently. Inspect actual manifest filename (0.22 worker references manifest.webmanifest). Check install/offline behavior and GitHub Pages deployment. Only deliver changed files if manual upload needed.
- First task: audit repository/version and invitation flow (0.22), resolve deployment if still failing, then test role isolation. Next implement cloud features incrementally per spec. Prefer small reviewable commits; no unnecessary paid services. Budget target <= JPY 5,000/month for prototype.
- Communicate in Japanese; summarize changed files, tests, risks and exact next action. Do not claim background work beyond actual task execution.
