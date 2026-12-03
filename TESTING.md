# Test BudgetBites

[Overview](README.md) · [Startup](STARTUP.md)

Run from the repository root. The commands below use an activated virtual environment. macOS/Linux: `source .venv/bin/activate`; Windows Git Bash: `source .venv/Scripts/activate`. Alternatively, replace `python` with your virtual environment's executable.

## 1. Offline automated checks

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Default discovery is limited to `tests/`. Unit tests use isolated database fixtures; application integration tests exercise actual routes, middleware, migrations and services with controlled provider responses. These are real application checks with substituted external I/O, not evidence of live model/provider quality. TestClient does not execute browser JavaScript.

| Scope | Command |
| --- | --- |
| Integration workflows | `python -m pytest tests/integration -m integration -q --strict-markers` |
| Dietary/tag checks | `python -m pytest tests/test_diet_regressions.py tests/test_local_food_pivot.py -q` |
| Nutrition overview and harvest cards | `python -m pytest tests/test_notice_summary.py tests/test_budgetbites_harvest.py -q` |
| Pickup and schema upgrades | `python -m pytest tests/test_harvest_pickup.py tests/test_migrations.py -q` |
| Calendar and scoped checks | `python -m pytest tests/test_calendar.py tests/test_verification_status.py -q` |
| Closest-plan and variety behavior | `python -m pytest tests/integration/test_closest_plan.py tests/integration/test_meal_variety.py -q` |

To count current collected cases, run `python -m pytest --collect-only -q`. Do not reuse historical test counts or add overlapping runs together.

## 2. Coverage

```bash
python -m coverage run --source=app -m pytest -q
python -m coverage report --fail-under=90
python -m coverage json -o test-results/python-coverage.json
```

Coverage measures executed Python application lines, not plan accuracy, browser coverage or allergy safety. Report the tested commit, command and complete outcome. CI retains a 90% line-coverage gate; a configuration file does not prove CI passed.

## 3. Frontend and browser checks

Requires Node.js 20+:

```bash
npm ci
npm run test:ui
npx playwright install chromium
npm run test:e2e
npm run test:e2e:audit
```

Browser scripts start their own local app with disposable state and no LLM key. Failure artifacts go to ignored `test-results/`. On Linux, missing browser libraries may require `npx playwright install --with-deps chromium` with appropriate installation permissions. A blocked browser launch is a blocked check, not a pass. CI defines separate Python, integration and browser jobs in [.github/workflows](.github/workflows).

### Mobile layout and touch workflows

With the Python virtual environment activated and Node.js 20+ installed:

```bash
python -m pip install -r requirements-dev.txt
npm ci
npx playwright install chromium
npm run test:e2e:mobile
```

The script starts its own app on `127.0.0.1:8145`, uses a disposable database and operator account, clears model keys and blocks non-local browser requests. It does not touch your local database, call a paid model, connect a retailer or place a real order. Use `E2E_MOBILE_PORT` to choose another free port. `PYTHON` can point to your virtual environment executable if it is not activated.

Landing checks inspect the actual bounds of the hero text and sample-day cards, not just the document width: a decorative `overflow:hidden` container can otherwise conceal clipping. They cover all seven sample days in light/dark themes and enlarged root text at every viewport. To run only these checks:

```bash
npm run test:e2e:mobile -- --landing-only
```

Checks cover 320, 375, 390, 430, 768, 1024 and 1440px widths, public authentication pages, all preference steps, both goals, pantry draft preservation, generation, daily meal dialogs, nutrition/plan notes, grocery persistence, ten harvest cards, image/text boundaries, share filtering, pickup reservation/collection, history and dark-mode persistence. The shopping component fixture renders the production Jinja template with synthetic listings to test quantity controls and verify the fixed review bar does not overlap navigation. That fixture is layout evidence, not live Kroger integration evidence.

`test-results/mobile/` contains screenshots and a JSON layout report from a successful run; on failure it contains a screenshot and the command exits unsuccessfully. `.github/workflows/mobile.yml` runs this suite for `Final_Demo`/`KS_Work` pushes and pull requests. Browser installation failures or unexecuted checks are not passes.

Before a demo, also use the hosted URL on an actual iPhone/Safari and Android/Chrome: open the keyboard, rotate the device, check notch/home-indicator spacing, save preferences, open/close a recipe and complete a prototype harvest order. Chromium emulation does not verify every browser engine, native keyboard or physical safe-area behavior.

## 4. Manual acceptance checks

Use disposable accounts and record observations, tester, date, commit and evidence. Do not label a written procedure as executed. Preserve failures and blocked attempts.

| Workflow | Check |
| --- | --- |
| Preferences | Save both nutrition goals; reload; exercise minimum/maximum budgets and invalid input. |
| Planning | Generate, pin, swap, skip/restore days and regenerate; preserve pins and correctly identify previous preferences. |
| Nutrition notices | Compare daily totals with saved goals; expand original messages; ensure outside meals remain unverified. |
| Dietary restrictions | Challenge compound foods and unknown identities; ensure unsafe candidates are not saved as valid. |
| Grocery/pantry | Add/edit stock; check purchased quantities; verify failed actions do not partially change inventory. |
| Check-in/history | Mark cooked/skipped, rate, settle once, undo where allowed and inspect archived dates. |
| Harvest cards | Inspect desktop/phone layout, separate photo/text frames, filters, share contents and dietary conflicts. |
| Pickup | Place the same order twice; verify one active order; pack → ready → collect with code; reject unauthorized access and wrong codes; cancel and check capacity release. |
| Owned ingredients | Add stock only after collection and explicit ownership confirmation; repeat without double-counting. |
| Google Calendar | With a connected test account, sync twice without duplicates; verify unrelated events remain; disconnect. |
| Kroger | Connect, select a store, match quantities, review then transfer once; inspect the actual cart before retrying an uncertain result. |
| Visual/accessibility | Check narrow screens, keyboard disclosure controls, light/dark themes, readable warnings and absence of overlapping images/text. |

The detailed 24-case register remains in [CSV](docs/manual/MANUAL_TEST_LOG.csv) and [JSON](docs/manual/MANUAL_TEST_LOG.json), including steps and expected results. It covers boundary, size-limit, structure and format-validity tests. Its recorded execution status is authoritative. [Historical story mapping](docs/acceptance/story-map.json) preserves story-to-test/manual-case relationships; it is not proof every criterion passes.

## 5. Optional live checks

These are deliberately outside default discovery. They may spend money or change connected accounts; run only with suitable test accounts and explicit intent. Offline tests do not establish real authentication, shopping availability, dietary correctness or payment behavior.

### Live OpenAI model checks (real requests)

These three cases use the application's actual OpenAI client and prompts. The transport forwards requests to `https://api.openai.com`; it does not return stubbed answers. The app runs in-process against a disposable, migrated SQLite database, so it does not alter your local users/plans or require a running Uvicorn server. This is live-model application integration testing, not a deployed-browser test.

| Case | What must pass |
| --- | --- |
| `smoke` | The real preference interpreter returns JSON that excludes mushrooms, sets Monday to zero cooking minutes and Wednesday to 15. Both the raw model answer and merged preferences must be correct; offline fallback cannot pass. |
| `week` | Generate a seven-day, 21-meal week with a $200 budget, 75g daily protein target and 2,000-calorie goal. Check raw slot coverage, approved recipes, basket cost, protein and weekly calorie tolerance; then check saved-plan validators, at least seven distinct dishes, no dish repeated more than four times, recipe/grocery/calendar views, pinning, cooking, rating and check-in. |
| `restricted` | Generate a vegetarian, nut-allergy week. Check the raw selected recipes against ingredient restrictions and budget; then inspect the saved plan's ingredient tags, full coverage and variety. This does not establish product-label or cross-contact safety. |

**Setup:** install `requirements-dev.txt` and put your own active `OPENAI_API_KEY` in ignored `.env`, as described in [STARTUP.md](STARTUP.md). The suite defaults to `gpt-4o-mini` independently of your app's `OPENAI_MODEL`; only it and its priced snapshot are allowed. Environment credentials take precedence over `.env`. No API key is included in this repository. Use synthetic preferences only.

Start with the cheapest case (one real request):

```bash
python -m pytest live_tests --run-live --live-case smoke --live-max-calls 1 --live-budget-usd 0.02 -q
```

Optional combined run with **a shared cap of three API attempts**, not three per test (this can exhaust the cap when any case needs retries; separate runs below are recommended):

```bash
python -m pytest live_tests --run-live --live-case all --live-max-calls 3 --live-budget-usd 0.05 -q
```

Recommended: run one planning case at a time, allowing up to three requests each:

```bash
python -m pytest live_tests --run-live --live-case week --live-max-calls 3 --live-budget-usd 0.05 -q
python -m pytest live_tests --run-live --live-case restricted --live-max-calls 3 --live-budget-usd 0.05 -q
```

Each separate command has a fresh budget. Do not use parallel workers or include `tests/` in the same invocation: offline fixtures deliberately clear provider keys. An incomplete model response may trigger the app's gap-filling request, consuming the shared cap. If the cap is exhausted, remaining enabled cases fail rather than silently count as passes. Authentication errors, rate limits, invalid JSON, model-quality failures and spending limits remain failures. They are not evidence that the user's constraints are impossible. Do not repeatedly rerun a failure without inspecting it.

OpenAI planning uses strict JSON Schema: each slot has its own enum of approved recipe names, and gap-repair calls constrain days/slots to those still required. Coverage, ingredient tags, nutrition, budget and variety still need independent checks; structured output alone does not prove those properties. The strict live assertions remain in place.

Production compares the real-model candidate with locally generated alternatives. A local winner is allowed, but **cannot hide a bad raw model response**: those raw assertions run independently. The report records the saved engine so a local winner is never presented as an AI-selected plan. Model outputs can vary; a failed goal check is a useful observed quality failure, not a reason to replace the answer with a fixture.

Every enabled run writes `test-results/live-openai-report.json`: case outcomes, UTC times, model version, HTTP status, attempts, token usage, estimated cost, stop reason and completed quality checks (saved engine, coverage, variety and nutrition/budget metrics). It omits credentials, request text and raw responses. Copy the report immediately if preserving multiple runs; the next invocation overwrites it. Record `git rev-parse HEAD` with your evidence. A few live checks are a smoke evaluation, not a statistically representative accuracy benchmark.

Spending estimates use the reviewed rates in [the cost guard](live_tests/cost_guard.py), conservative input reservations and a 2,000-token output cap per request. The guard is not an OpenAI billing/account-wide limit; timeouts may still incur charges. Review rates before use. These tests are not part of ordinary CI and skip without `--run-live`. A skipped test is not a live success. The offline harness checks in `tests/test_live_quality_contract.py` and `tests/test_live_cost_guard.py` verify the assertions and spending controls; they do not contact a provider or count as live evidence.

For a read-only Kroger smoke test, first connect a test shopper account and set `LIVE_KROGER_USER_EMAIL` (and optionally `LIVE_KROGER_ZIP`) in `.env`:

```bash
python -m pytest live_integrations --run-integrations --integration-service kroger -q
```

For Calendar/Instacart checks, inspect [the live integration fixtures](live_integrations/conftest.py) and [cases](live_integrations/test_platforms_live.py) before enabling their explicit flag. They use configured connected accounts and can create temporary calendar events or external list links. Read each case's cleanup behavior first. Do not run against someone else's account.

## 6. Evidence and reporting

Keep raw outputs under `docs/evidence/`, `evals/` or ignored `test-results/` as appropriate. Existing evidence is historical, with its original scope and dates. Earlier partial runs, browser-launch failures and unresolved full-suite caveats must not be converted into current passes. The latest UI work had targeted checks, not a newly certified complete suite. Re-run the full suite and browser checks on the merged branch before pushing or presenting reliability statistics.
