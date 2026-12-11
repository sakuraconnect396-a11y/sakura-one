# Pre-release gate — configurable training
Do not deploy or apply migrations to production until verified.
## Staging
- Apply migrations 202612110001–003 in order to a disposable database with the existing schema. Verify existing training log grants and policies, helper signatures, and PostgREST relationships.
- Two teams, two coaches, two athletes, linked and unrelated parents, withdrawn athlete, anonymous client. Check direct REST and RPC calls, not only UI.
- Coach can create/edit/hide/reorder own team definitions; other teams and noncoaches cannot mutate; anonymous cannot read. Unit cannot be changed. No direct deletion.
- Athlete can create own diary only; parent reads linked diary only; other team/athlete and withdrawn writes denied. Confirm actual read policy for withdrawn accounts against product requirements.
- Atomic rollback on unknown/inactive/foreign metric ID, negative or malformed value, excessive precision/range. Zero stored; omitted metric absent.
- Test concurrent submissions and lost response; add idempotency before release. Verify no duplicate records on retry.
## Browser
- Login/logout and switch teams during pending requests. No previous team's options or diary content.
- Add custom category, save, reopen, copy, batch edit, rename and hide. Existing label survives; hidden label cannot be newly selected. Resolve prototype free-entry bypass and built-in/custom duplicate labels before release.
- Coach and athlete forms: numeric validation, blank vs zero, network errors, reload, parent read-only.
- Verify history query embedding and pagination; no unrelated athlete data.
- Complete diary edit, coach history, standard diary fields, per-event metric targeting, aggregation and rankings before claiming full feature.
- Run existing browser tests and JS syntax check. Verify mobile layout.
## Release
- Merge with Codex publish/member calendar changes without overwriting either.
- Update app version and service worker cache together only after passing tests. Record migration application and deployment.
- Current state: draft branch, SQL not applied, tests not run, no release.
