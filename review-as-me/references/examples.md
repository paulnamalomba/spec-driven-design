**Example drafts**

The paths, lines and outcomes below are illustrative. Replace them with verified evidence. The location labels identify where each comment goes. Omit those labels when GitHub displays the anchor.

**Code review with three inline comments**

`src/components/layout/layout.css:84`

The avatar now uses `--header-shortcut-foreground` like the other top bar actions. Noted, good.

`src/modules/dev/telemetry/schemas.ts:31–36`

Same validation pattern as the other telemetry schemas. Good.

`src/modules/identity/hooks.ts:47–51`

Just a note, we already have the profile here. We can pass `me.data` to both controls and keep the loading check in one place.

**Separate PR comment**

**Ready to merge.** The profile and telemetry tests passed. I haven’t checked the screens on mobile yet.

**Code review with related points on one line**

`openapi.json:812–819`

- The last merge added a `409` response to `POST /invites`. The merged preview drops it.
- The regenerated client now rejects the `409` branch in `src/invites/InviteForm.tsx:67` at typecheck. Please regenerate from the current spec.

**Separate PR comment**

**Hold off on merging.** Please restore the `409` response and rerun typecheck and the duplicate invite test.

**When the apparent conflict disappears**

`openapi.json:812`

Checked the merged result. The `409` response is still there. Only the property order changed here.

**Separate PR comment**

**Ready to merge.** The generated client matches the spec and the invite tests passed.

**When approval has already been submitted**

**Approved for merge.** We can verify the narrow layout separately.
