# Chat v1 beta integration gates

- Keep legacy team_messages_052 RPC and history available until migration is verified.
- Mount the new contact panel only in the isolated beta build with explicit betaEnabled=true; use the existing authenticated request and membership provider.
- Dispose on logout, contact tab exit, and membership refresh. Never cache private API responses.
- Verify chat_rooms and chat_messages schema and RLS against beta before enabling.
- Exercise coach, athlete, parent, unrelated team, revoked membership and sibling accounts independently.
- Verify room switching, duplicate submissions, uncertain network results and history preservation.
- Do not publish to production until backup, migration and rollback checks pass.

Status: draft modules exist; actual beta integration and server verification remain pending.

## 1.0 approved audiences (scoped dispatch candidate)

- `drafts/chat_scoped_dispatch_v1.sql` uses a new private message store, not a copy or rewrite of either legacy chat store. The old surface is unchanged until there is a verified cutover.
- A coach can send to all, one athlete, athletes at a site, all athletes, one guardian, guardians at a site, or all guardians. One account is counted only once. A guardian's site is determined through an active linked athlete. Direct messaging continues to respect the team's existing opt-in.
- Recipients must be both listed at send time and currently eligible. Removing a link, role, or campus assignment cannot grant access. New members do not get old scoped mail. A member's reply to a coach's message is private to that sender, not to the audience.
- The coach's target picker returns athlete labels or linked-child labels and team-local guardian IDs, never account email addresses. The candidate does not send email, push notifications, or external messages.
- The target picker, inbox, and private reply screen can be rehearsed with `--scoped-chat-rehearsal`. This switch only builds for the synthetic project on HTTP loopback, and the standard package excludes the screen module. Preview the selected audience; if the recipient set changes before saving, reject without delivering, even when the count stays the same.
- CI rehearses coach send, guardian private reply, and coach moderation of a same-role discussion through isolated authenticated APIs. Group replies are opt-in per role-specific announcement, are not allowed on broadcasts, and require current access for the originating coach and the participants. Group recipients remain limited to qualified members of the original audience. Withdrawal hides a reply from the group without deleting the stored row. Before switching screens, verify the legacy cutover. Preserve old history while preventing disallowed new legacy sends on the server; confirm both old API routes and both client versions in isolated Auth plus backup/restore. Do not enable in the public build before those checks.

## Commit-safe legacy cutover (not activated)

- The loopback candidate reads the team-wide archive and its cutover status in one authenticated snapshot. Switched teams see the old history and allowed withdrawals, but no send/edit controls. An unavailable response clears the history and does not enable the composer. An unswitched or rolled-back team retains its previous behavior. The normal build does not call this candidate API.
- The separately packaged legacy room screen uses the optional room migration. It gets status plus history under the existing room RLS and keeps existing withdrawals and read receipts while the old compose and edit actions are hidden. Unavailable or revoked access clears the displayed history and does not offer a composer.
- For synthetic screen checks, `--scoped-chat-rehearsal --legacy-room-rehearsal` packages the new contact panel and both old histories on the same loopback origin. The extra room modules can never be included in an ordinary beta build, a non-loopback rehearsal, or against a different backend. A deployment to the regular URL is not part of this rehearsal.
- Still required for release: coordinate the same-origin client rollout with the database change and verify cached old clients. The legacy room migration is only for a verified room installation; the normal distribution must not enable this separately packaged screen. No toggle is enabled on a live team.

- Apply the state and team-wide guards in a disposable restore first. If all three legacy room tables are present, also review their catalog and apply the separate room guard. The switch refuses a partial room schema, a disabled guard, or missing scoped send/inbox RPCs. Installing the migrations alone changes no team's state.
- Only after the new client is verified and enabled for the approved team, use the operator-only switch. It serializes against active legacy writes. Afterward both legacy chat models retain their original audience and history, but cannot create new conversations/send/edit through old paths. Ordinary archive/soft withdrawal, revocation of a legacy room member, and album access remain available. No browser endpoint can switch a team.
- Roll back only under release-owner authorization. Switching back re-enables the legacy write rules, including the old role behavior; no messages are deleted or migrated by either switch.

## Owner tap-through demo

- `demo-contact-v1.html` shares the actual contact UI with the isolated candidate, but all demo data and responses are in this tab's memory. It mounts only on local loopback or the pinned commit preview URL, has no authentication, no API network permission, and is omitted from the normal beta package. Do not enter real contact information. Role switches and reset are demonstration controls, not production privileges.
- The pinned commit preview includes a second link next to the original demo button, and the contact demo links back to that landing page. The familiar public URL and its original demo entry are unchanged. A separately reviewed public-demo-only update could add an entry without modifying real authentication, database migrations, or team settings.

- The same in-memory demo lets the owner try athlete/guardian attendance answers and the coach-only history, including a past month, stale-answer protection and retry. These fixtures are not connected to the authenticated attendance APIs.
