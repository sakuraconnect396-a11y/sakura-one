# Beta 164 — compact location administration, scoped writes
2026-12-25 JST. Published only to the existing beta site; no database or regular public-site changes.
- Site source 785610eddda41f7b94c988d5ad1ee26ca0b3b84c; index SHA-256 566d52ed51578d23ab4a1d5eeaf3c36da5409ba2998c71b0bb87105660b68e68.
- Saved version 164, deployment appgdep_6b2db80bbc5c819197a785728adece81 succeeded. Public response matched the index excluding Cloudflare's injected challenge script.
- Location management: collapsed initially, concise count/status, explicit reload, pink selected days, retain unsaved edits on collapse, warn before reload.
- Previous team rows and draft input are cleared on team switch; stale requests ignored. Existing API writes check team, location ID and old active status and require exactly the returned row. No schema changes; coach-only controls.
- Synthetic browser regression: location admin, role hiding, pink theme and roster passed. No real athlete or production writes.
