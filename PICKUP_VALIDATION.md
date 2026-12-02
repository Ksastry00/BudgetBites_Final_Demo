# Pickup update verification

The release test command is:
```
python -m pytest tests/test_harvest_pickup.py tests/test_budgetbites_harvest.py tests/test_local_food_pivot.py tests/test_diet_regressions.py tests/test_migrations.py -q
```

Coverage includes:
- Persistent confirmation, stable repeat submissions, immutable order snapshots and preserved history after bag edits.
- Operator-only packing/ready transitions, code verification, repeated collection and invalid state transitions.
- Cross-account order privacy, access control and CSRF through existing middleware.
- Window capacity, share stock caps, no partial order after rejection, capacity release on cancellation, and reordering after cancellation.
- Distinct-account group membership instead of seeded counts or duplicate-order counts.
- Timezone-aware Friday 6 PM cutoff and next-Saturday rollover.
- No pantry stock from selection, reservation or collection. Explicit physical-ownership acknowledgement adds quantities once.
- Migration from 0002 to 0003 preserves an existing user. Existing migration tests are included.
- Existing catalog, dietary tags and local sourcing tests remain included.

69 tests passed in the release run (see final response for confirmation). Compilation and git diff whitespace validation passed. No new coverage percentage or full-suite pass is claimed. The earlier full-suite caveat remains in BUDGETBITES_VALIDATION.md. Browser visual verification was not performed in this update.

The new tables are added automatically on application startup; no data reset or extra dependencies are required. Prior sample confirmation preferences are not promoted into fulfillment orders: create an order through the new checkout.

Operational boundary: pickup logic works locally and persists to the app database. The sandbox does not dispatch to actual partners, collect money, claim a physical appointment with Morven/markets, or verify supplier inventory. One consistent notice communicates that scope; repeated qualifier copy and unsupported savings claims were removed from the UI.
