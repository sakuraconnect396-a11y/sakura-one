# Beta165 candidate — competition records in a compact view
Based on the exact published Beta164 index SHA-256 566d52ed51578d23ab4a1d5eeaf3c36da5409ba2998c71b0bb87105660b68e68. Candidate index SHA-256 925341cf168818a1aa6ce34a0c04ca7a61d8b7c2d4451564dfcc91de741f198a.
- Keep PB overview and the filterable records list prominent. Registration is a collapsed pink section in athlete/coach views, with the mounted form retaining draft contents on collapse. Parent remains read-only.
- In-flight or ambiguous registration is identified in the section summary and automatically opened when a pending attempt is remounted. Existing idempotency/confirmation and API code unchanged; no automatic send, no schema change.
- Growth graph and PB history are a separate collapsible section for all three roles. The original calculations and full history remain. Remove redundant repeated caveat from coach list while preserving caveats in PB overview/chart.
- Clarify search count as 名を表示; same-name disambiguation retained.
- Synthetic tests use mobile 320px at 125% text and intercept requests. No real accounts/data used.
- Verified: three-role competition filters and PB overview; notes (including lost-response readback without resend, collapsed draft and pending confirmation); 1,003-person picker with duplicate names/no match/team switch; record cards, eligibility/ranking and read-only parent/sibling switching. Login-free fixture demos passed. Exact site inline JS syntax passed.
- All three role-wide pink theme checks passed. Published only to beta: source aeda654e28c5ff414505e249a48c118afabceeeb, saved version 165, deployment appgdep_6b2dbdf776a0819193c0371eeabcb31a succeeded. Public HTML matched candidate SHA after excluding Cloudflare injection. Normal public site and real database unchanged.
