# PlateJoy: Charlottesville local-food update

## Install the commits (Git Bash, Windows or macOS)
Save KS_Local_Food_Pivot.bundle to Downloads. In your repository:

```bash
git status
git switch KS_Work
git fetch "$HOME/Downloads/KS_Local_Food_Pivot.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

Commit or stash existing changes first. This is a normal merge, so it preserves your team's commits; do not replace the entire repository or database. Do not push until you have checked the merge locally.

Install dependencies using your existing virtual environment, then restart the server:

Windows Git Bash:
```bash
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

macOS:
```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## What works
- Existing survey, generation, closest-plan fallback, grocery list, and integrations stay available.
- Server-owned ingredient identities and tags cover the nutrition catalog and identified compound-food regressions. Restricted users cannot receive a newly validated candidate containing an unknown identity. Provider-supplied tags cannot clear server tags.
- Recipe pages display ingredient tags. Legacy saved plans are not automatically certified or rewritten; regenerate them to apply the new rules.
- Variety receives more weight in closest-plan ranking. Existing nutrition protection, pinned meals, safe eligibility, and bounded repair remain in force. Variety is a soft objective, not a promise that every meal is unique.
- Local harvest navigation and grocery link open /local-food.
- This page matches the current unpurchased shopping ingredients to seasonal discovery categories and saves a per-account sourcing shortlist. It works even before a plan exists and does not silently alter pantry, purchases, or plans.
- A working quote calculator charges for whole cases, handling, and unallocated shares. It never assumes bulk is cheaper. Each buyer receives one equal share; fractional individual share quantities must be agreed separately.

## Manual walkthrough
1. Register/sign in, generate a plan, open Grocery, then Explore local harvest.
2. Save/remove a seasonal category; reload and confirm persistence. Sign in as a second user and confirm their shortlist is separate.
3. Follow the official Morven, City Market, and Ix source links.
4. Enter $30/case, 10 shares/case, 12 buyers, $6 handling. Expect 2 cases, $66 total, $5.50/buyer, 8 unallocated shares.
5. Try zero buyers or invalid amounts; the request must fail without saving anything.
6. Open a recipe and inspect ingredient tags. Regenerate with a dietary restriction and inspect the resulting plan.

## Data and launch requirements
The local source directory names real organizations but does not assert signed partnerships. Seasonal categories are discovery examples, not live inventory. No order, reservation, payment, discount, pickup location, or fulfillment promise is fabricated. Existing external shopping remains available for missing items.

Before enabling local ordering: obtain partner permission, actual quotes and quantities, dated inventory, collection arrangements, cancellation/refund procedures, and an authorized payment workflow. Keep donations and subsidized CSA access separate from resale stock. The existing calculator and shortlist can be used while these are arranged.

Tag records live in app/data/ingredient_tags.json. Compound-food tags are conservative potential contents. Oats, cereal and granola have gluten tags unless a distinct verified product identity is added. Tags do not establish manufacturing cross-contact or product-label safety; halal tags do not certify meat sourcing. Any reviewed tag change should include tests. Unknown identity is unverified, not proof that it contains an allergen.

Source directory: app/data/local_food.json. Update actual availability only after source confirmation; never use illustrative prices as live supplier quotes. No new credentials, paid API calls, database reset, or database migration are required.
