# Validation for the local-food pivot

Focused verification (offline; no provider key or external purchase used):
- 37 local-food/tag tests passed, including hidden-allergen tags, unknown-identity rejection, unsafe-provider persistence, account isolation, CSRF, existing-plan compatibility, and invalid quotes.
- 8 existing diet regression tests passed.
- 11 existing variety integration tests passed, covering repeated-plan repair, goal protection, pins, partial weeks, restricted recipe pools, and production planning routes.
- Python compilation and git diff whitespace checks passed.

56 focused tests passed across these runs. A broader suite was started but was not completed within the requested time box; no full-suite pass or new coverage percentage is claimed. These results do not certify product labels, cross-contact, supplier availability, or a real ordering integration.

No partner API, payment processor, order, or delivery was invoked. Local discovery URLs are official source links, not a declaration that those organizations have signed agreements with PlateJoy.

Re-run on your computer:

Windows Git Bash:
```
.venv/Scripts/python.exe -m pytest tests/test_local_food_pivot.py tests/test_diet_regressions.py tests/integration/test_meal_variety.py -q
```

macOS:
```
.venv/bin/python -m pytest tests/test_local_food_pivot.py tests/test_diet_regressions.py tests/integration/test_meal_variety.py -q
```

Then run the complete suite before pushing your merged branch.
