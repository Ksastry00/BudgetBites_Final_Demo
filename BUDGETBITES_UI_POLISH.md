# BudgetBites: clearer notices and sidebars

## Install
Save BudgetBites_UI_Polish.bundle directly into Downloads, then run from the existing repository:

```bash
git switch KS_Work
git fetch "$HOME/Downloads/BudgetBites_UI_Polish.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

Restart the app using your existing virtual environment. This complete-history bundle includes the prior recipe and pickup work. No additional dependencies, credentials, migration, database reset, or push are required for this UI change.

macOS:
```bash
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Hard refresh the page if the old styles are cached (Command+Shift+R on macOS).

## Changes
- Compact notices: clear heading, short context and a single primary action.
- Red for failed generation, amber for plan differences/review, teal for saved updates, and neutral styling for informational notices.
- Existing-plan preservation and stale-preference notices remain explicit.
- Shopping, calories and protein differences are visible in short metric chips rather than a large paragraph.
- Check labels and statuses remain visible at all times. Expand rows for supporting detail. Dietary/kitchen conflicts open by default, and an allergy label reminder stays visible.
- Unknown or unrecorded checks remain identified; no “all clear” status is substituted.
- Separate budget/nutrition card with total, delta, accessible budget meter and three small statistics. Price provenance and calculation detail expand on demand. Daily figures explicitly cover only planned meals.
- Warnings retain their full content in an expandable notes card. Duplicate strings are removed from display only; stored warnings and validation decisions are unchanged.
- Prep days become expandable rows showing time and recipe count, with portions and storage details inside.
- Removed the sidebar's separate scroll region. On small screens the cards stack below the calendar.
- Shortened preferences/harvest sidebar guidance without removing the prototype scope notice or dietary cautions.

## Verification
Existing calendar, scoped-check, stale-preference and closest-plan integration tests were run. Verification tests now inspect labeled check/status attributes rather than the previous exact `<strong>` HTML structure; safety assertions were retained. 39 targeted tests passed: 27 calendar/scoped-check/preference tests and 12 closest-plan integration tests. All templates parsed and git diff whitespace checks passed. No new validation rule, planner algorithm, order state, nutrition number or warning text was changed.

No complete-suite pass or new coverage percentage is claimed. Browser screenshot verification was unavailable; keyboard interaction uses native details/summary controls without JavaScript dependencies. Test visually on desktop and mobile before presentation.
