# BudgetBites local harvest update

## Install (existing Windows Git Bash or macOS clone)
Download BudgetBites_Local_Harvest.bundle directly into Downloads. It contains complete Git history, including the previous ingredient-tag/local-food update; that earlier bundle is not required.

From your existing repository, commit or stash unfinished work, then:

```bash
git switch KS_Work
git fetch "$HOME/Downloads/BudgetBites_Local_Harvest.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

If there are conflicts, resolve them before running or pushing. Do not use a hard reset or replace your database. No push happens automatically.

macOS:
```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Windows Git Bash:
```bash
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit http://127.0.0.1:8000/local-food. Existing credentials, .env, database filename, integration ownership markers and user history are preserved. The UI, email subjects, shopping-list titles, calendar export branding and planner prompt use BudgetBites. Google OAuth application branding remains a Cloud Console setting.

## Walkthrough
1. Generate/open your plan, then open Local harvest.
2. Browse four illustrated sample shares: winter vegetables, eggs/chicken, plant proteins and roasting roots. Prices and individual-basket comparisons are labeled samples.
3. Expand recipe ideas for each share. They are real catalog recipes and respect your recorded dietary restrictions and ingredient exclusions.
4. Select 1–3 demo shares and save. Repeating the action updates the same selection rather than multiplying it. A sample group's progress updates by one member for your account, regardless of share quantity.
5. Review the bag and choose a proposed pickup concept. Complete demo checkout to get a persistent, idempotent BB-DEMO receipt. Nothing is sent externally and no payment is collected.
6. Change quantities to revise the bag; this invalidates the previous demo receipt. Set quantity to zero to remove a share.
7. Choose Plan meals around my shares, then Save & generate in Preferences. Selected ingredients become soft preferences, not purchased stock. Full shopping costs remain estimated until actual pantry ownership is recorded.
8. Existing Kroger, calendar, grocery and plan controls stay available. The shortlist and whole-case quote calculator remain available below the new experience.

The preview date is the upcoming Saturday in the configured planning timezone. It is illustrative, not a real collection appointment. Pickup choices require partner authorization before launch.

## Expanded catalog
The catalog now has 172 recipes, up from 110: 62 additions. Fifty seasonal/protein combinations and twelve distinct dishes include chicken lettuce cups, turkey chili, shrimp-edamame fried rice, tofu peanut noodles, chickpea curry, lentil soup, salmon cakes, tuna/white-bean salad, bean-and-egg skillet, tempeh wraps and protein breakfasts.

New recipes use existing sourced nutrient identities, explicit unit conversions, server-owned dietary tags and demo package estimates. Nutrients are calculated from ingredients. No live local nutrient or price feed is claimed. Recipe choice remains constrained by dietary exclusions, equipment, pins, budget/nutrition goals and existing bounded variety repair. More options are available; no unconditional diversity guarantee is made for highly restricted inputs.

## Official source details checked December 2, 2026
- https://morven.virginia.edu/mkg-csa: real CSA serving UVA and the community; variable seasonal crops; page says Fall 2026 full and points to spring updates. Prior harvest examples include greens, roots and squash-type seasonal produce. Our sample shares do not represent its inventory or pricing.
- https://marketcentral.org/vendors: cooler-season market categories include meats, eggs, mushrooms, kale, stored potatoes/squash and other produce; tempeh and grains are also listed. Categories do not confirm a particular vendor's weekly stock.
- https://marketcentral.org/farmers-market-at-ix: official market directory and visit information.
- https://www.charlottesville.gov/619/Charlottesville-Farmers-Markets: official city market information.

Names identify actual local resources; no signed agreement, endorsement, bulk quote or availability is represented. Demo supplier labels say “concept” and a persistent demo notice applies to inventory, counts, prices and pickups. Real accounts' email addresses, names or fabricated testimonials are not used as social proof.

## State and launch boundary
Demo selections/receipts are private per account and stored in existing UserPreference JSON. No migration, database reset, live API key, payment account, or new dependency is required. No demo collection, purchase or reservation adds to the pantry or marks groceries as bought. Dietary conflicts are checked again on confirmation. Changing preferences can invalidate a previously suitable share.

Before launch, replace fixture data with authorized inventory and quotes, actual minimums, cancellations/refunds, payments, pickup permissions and handling procedures. Preserve the approval/review boundary. Do not turn off demo labeling until those operations really exist.

## Tests
```bash
python -m pytest tests/test_budgetbites_harvest.py tests/test_local_food_pivot.py tests/test_diet_regressions.py -q
```
Additional planner/catalog regression suites and their results are recorded in BUDGETBITES_VALIDATION.md. Tests run offline without spending provider credits. Browser screenshot verification was unavailable because the Chromium download failed in the execution environment.
