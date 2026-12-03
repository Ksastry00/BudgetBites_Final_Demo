# BudgetBites

Meal planning for UVA students: plan a varied week around your budget, nutrition goals, dietary restrictions, pantry and cooking availability. Explore Charlottesville-inspired harvest shares and coordinate pickup through a local prototype workflow.

**Start here:** [Local setup and configuration](STARTUP.md) · [Testing instructions](TESTING.md)

## What it does

- Guided preferences with simultaneous calorie/protein goals and kitchen/schedule settings.
- Weekly calendar, recipe details, pins, swaps, regeneration and private history.
- Responsive phone/tablet layouts: readable daily meal cards, five labelled navigation tabs, touch-sized controls and single-column shopping cards.
- Ingredient-tag screening, budget/nutrition checks and clear daily goal differences. Routine tradeoffs appear as plan notes; genuine failures, dietary conflicts and missing checks remain distinct.
- Pantry-aware grocery lists, package-cost estimates, cooking check-ins and ratings.
- Ten harvest-share options with local product photos, account-based group counts, orders, pickup codes, fulfillment, cancellation and explicit pantry receipt.
- Optional Google Calendar sync, calendar-file export and Kroger product/cart handoff. Instacart list links require separate developer access.

## How planning works

1. Read saved preferences, pantry and prior feedback.
2. Select from the approved recipe catalog using a configured LLM or the offline planner.
3. Rebuild ingredients, nutrients and prices from server-owned records; check dietary rules, coverage, pins and integrity.
4. Schedule preparation and improve recipe variety within bounded searches.
5. Save a usable candidate, showing budget, nutrition or timing differences when goals cannot all be met. Unsafe or structurally invalid candidates are rejected; an existing plan remains available if generation fails.

Protein/calorie targets are planning goals, not medical advice. Unknown ingredients are unverified for restricted users. Ingredient tags cannot establish product-label accuracy, cross-contact safety or halal certification.

## Prototype boundaries

The local harvest catalog, prices, stock limits and collection sites are sample configuration. Orders, permissions, pickup states and pantry receipt persist in the app database; no money is charged or supplier dispatch performed. Links to Morven Kitchen Garden and local markets do not establish partnerships or endorsements.

External shopping actions require account setup and explicit confirmation. Kroger handoff adds selected products to a cart; payment and final price/availability checks happen at Kroger. Calendar sync is explicit and one-way. Offline tests do not prove live-provider availability or successful human usability testing.

## Real-model testing

The opt-in OpenAI suite checks real preference extraction, a full nutrition-goal week and a vegetarian/nut-allergy week. OpenAI planning uses a strict response schema with exact recipe names permitted for each meal slot. The suite verifies raw model answers before repairs can hide mistakes, then exercises saving and using the generated plan. Ordinary tests remain offline and free.

With your own `OPENAI_API_KEY` in ignored `.env` and development dependencies installed:

```bash
python -m pytest live_tests --run-live --live-case week --live-max-calls 3 --live-budget-usd 0.05 -q
```

This runs the weekly case with up to three paid API attempts. Run `smoke` and `restricted` separately to give each its own retry allowance. Each command writes `test-results/live-openai-report.json`. The price guard uses estimates, not an account-wide billing cap. Live results must be measured with a valid key; collecting or skipping these cases does not prove model quality. See [testing instructions](TESTING.md#live-openai-model-checks-real-requests) for individual cases, limits and interpreting failures.

## Phone and tablet support

Phone screens show meals as daily cards instead of squeezing a week into seven columns. The public landing preview also reflows all seven sample days into two columns; hero text stays within the screen rather than being clipped by decorative overflow. Preferences, nutrition notes, groceries, harvest checkout and recipe dialogs fit narrow screens. History remains in the account menu; Kroger’s review bar sits above the bottom navigation. The shared [responsive stylesheet](app/static/responsive.css) loads after component styles; existing desktop layouts and server-side behavior are retained.

Run `npm run test:e2e:mobile` after the setup in [TESTING.md](TESTING.md#mobile-layout-and-touch-workflows). It checks 320–1440px Chromium viewports with synthetic accounts and no paid API calls. Emulation is not a substitute for a physical iPhone/Android check. The dedicated mobile workflow also runs on pushes to `Final_Demo` and `KS_Work`; inspect its result in GitHub Actions.

For this layout update, merge the supplied commits into `Final_Demo` and push to your fork with `git push demo Final_Demo`. Render can redeploy the same service; no new environment variables, credentials or database changes are required.

## Data and assets

| Record | Purpose |
| --- | --- |
| [Ingredient snapshot](app/data/ingredients.json) | USDA FoodData Central SR Legacy nutrient records, identifiers, source links, checksum and gram conversions. |
| [Recipe catalog](app/services/catalog.py) and [expanded recipes](app/data/recipes_expanded.json) | Original recipe templates; nutrients calculated from ingredient records. |
| [Ingredient tags](app/data/ingredient_tags.json) | Server-owned dietary tags and conservative compound-food screening. |
| [Package prices](app/data/package_prices.json) | Built-in estimates; user-entered local prices can override them. Not live market quotes. |
| [Harvest catalog](app/data/harvest_demo.json) | Sample share contents, prices and capacity. |
| [Photo provenance](app/static/images/harvest/provenance.json) | Generated concept imagery and prompts; not actual supplier photography. |

Ingredient units include explicit cooked/raw assumptions; consult the snapshot before changing quantities or nutrient mappings. USDA data source: [FoodData Central](https://fdc.nal.usda.gov/). Recipe and price estimates vary with brands, preparation and package sizes.

## Repository layout

```text
app/                 FastAPI routes, planning/services, models, templates and assets
migrations/          Non-destructive Alembic schema upgrades
scripts/             Development and evaluation helpers
tests/               Default offline unit and integration tests; browser/UI checks
live_tests/          Explicitly enabled, budget-limited paid OpenAI tests
live_integrations/   Opt-in external account tests
docs/                Historical evidence, story mappings and editable manual-test logs
evals/               Historical evaluation outputs
```

Stack: Python/FastAPI, SQLAlchemy/SQLite, Jinja2, Alembic; optional OpenAI/Anthropic and provider integrations. Node.js is required only for frontend/browser checks.

## Development

Use `KS_Work` for the team's shared work and `Final_Demo` for the presentation/deployment snapshot. Keep `.env`, API keys and local databases out of commits. Existing `platejoy.db`, integration ownership identifiers and some internal names remain for compatibility; do not rename the database during an upgrade.

The three maintained guides are this overview, [STARTUP.md](STARTUP.md), and [TESTING.md](TESTING.md). Superseded update notes and research readmes remain recoverable through Git history. Dated evidence under `docs/evidence/` describes past runs, not the current suite's result.
