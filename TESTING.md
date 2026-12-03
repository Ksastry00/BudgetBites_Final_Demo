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

A minimal paid OpenAI smoke test uses the existing budget guard:

```bash
python -m pytest live_tests --run-live --live-case smoke --live-max-calls 2 --live-budget-usd 0.05 -q
```

Set your own `OPENAI_API_KEY` and an allowed model from [the cost guard](live_tests/cost_guard.py). Review its recorded pricing assumptions before relying on the budget. Do not place this command in ordinary CI or run it to diagnose offline failures. Without `--run-live`, paid tests skip.

For a read-only Kroger smoke test, first connect a test shopper account and set `LIVE_KROGER_USER_EMAIL` (and optionally `LIVE_KROGER_ZIP`) in `.env`:

```bash
python -m pytest live_integrations --run-integrations --integration-service kroger -q
```

For Calendar/Instacart checks, inspect [the live integration fixtures](live_integrations/conftest.py) and [cases](live_integrations/test_platforms_live.py) before enabling their explicit flag. They use configured connected accounts and can create temporary calendar events or external list links. Read each case's cleanup behavior first. Do not run against someone else's account.

## 6. Evidence and reporting

Keep raw outputs under `docs/evidence/`, `evals/` or ignored `test-results/` as appropriate. Existing evidence is historical, with its original scope and dates. Earlier partial runs, browser-launch failures and unresolved full-suite caveats must not be converted into current passes. The latest UI work had targeted checks, not a newly certified complete suite. Re-run the full suite and browser checks on the merged branch before pushing or presenting reliability statistics.
