# BudgetBites: daily nutrition and harvest refinement

## Install
Save BudgetBites_Nutrition_Harvest.bundle directly to Downloads; no extraction is needed. From the existing repository, commit or stash unfinished changes, then:

```bash
git switch KS_Work
git fetch "$HOME/Downloads/BudgetBites_Nutrition_Harvest.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

Restart the app and hard refresh (Command+Shift+R on macOS). The bundle contains complete history, including the earlier pickup, recipe and UI updates. No new dependencies, API keys, database reset or additional migration are required by this update.

macOS:
```
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Nutrition overview
Repeated calorie/protein warnings are grouped into a single nutrition topic. A day-by-day table shows the actual saved meal totals, signed differences from the saved goals, and a weekly average. Review cells show text as well as color. The service does not use cached closest-plan totals or current preferences to reinterpret a historical plan.

The existing validator rules remain intact: daily calorie ±30%, weekly average ±10%, and the selected protein minimum. Legacy protein goals can check the average rather than individual days. Outside meals are explicitly marked unverified, never shown as full-day passes. Days without planned meals are not invented as zero-intake days.

Budget, schedule, variety and dietary messages have separate expandable topics. Dietary warnings stay open by default. Original messages remain accessible for both check details and stored warnings. No stored warning or validation decision is removed or changed.

## Harvest
Ten options now include winter harvest, eggs/chicken, plant-powered, roots, breakfast eggs, mushrooms/greens, winter roasting, beans/greens, chicken suppers, and a plant-protein duo. A category filter offers vegetables/roots or protein/breakfast. Share contents use existing nutrient identities and package mappings, and recipe previews respect dietary restrictions.

Beans and frozen edamame are described as pantry complements, not newly harvested local crops. Catalog quantities/prices are sandbox fixtures; the persistent prototype notice remains. New share IDs work with the existing bag, capacity, order, code, cancellation, fulfillment and explicit stock-receipt functions.

## Artwork
Built-in image generation produced a coordinated 10-panel editorial gouache illustration sheet. The project asset is `app/static/images/harvest-collection.png`. SVG viewports select each panel without stretching, with preserved aspect ratio. Images are decorative illustrations, not photographs or evidence of supplier stock. The hero uses the same artwork.

Final generation prompt:
“Use case: product-mockup. Asset: ONE cohesive food illustration contact sheet / sprite for BudgetBites harvest product cards. Create a wide landscape image with EXACTLY five equal-width columns and two equal-height rows, 10 perfectly aligned rectangular panels, no borders or gutters. Each panel background same warm ivory #f1eee4; soft premium editorial gouache illustrations with delicate paper texture, realistic recognizable ingredients, gentle grounded shadows, generous empty margin around centered objects. All subjects fully contained in their panel. Row 1 left to right: (1) kale leaves, carrots and butternut squash; (2) carton of eggs and wrapped unbranded chicken portion; (3) tempeh slices with cremini mushrooms and kale; (4) potatoes beets and carrots; (5) dozen brown and white eggs in open carton. Row 2 left to right: (6) assorted mushrooms and spinach leaves; (7) butternut squash and sweet potatoes; (8) bag of white beans with kale and carrots; (9) fresh chicken portions with carrots and kale; (10) tempeh blocks and green edamame pods. No typography, no logos, no hands, no people, no watermark. Uniform viewpoint and scale across all panels. Make this a tasteful coherent farmer-market ingredient illustration set, not emoji or flat UI icons.”

## Verification
53 targeted tests passed:
```
python -m pytest tests/test_notice_summary.py tests/test_budgetbites_harvest.py tests/test_harvest_pickup.py tests/test_verification_status.py tests/test_calendar.py -q
```

Checks cover grouping fourteen warnings into one topic/seven rows, tolerance boundaries, outside meals, empty/no-goal states, safety-first categories, ten share nutrient/price/tag mappings, dietary filtering, rendered table/retained messages, pickup and calendar regressions. Templates parse, JavaScript syntax and git whitespace checks pass. No full-suite result, coverage update or browser screenshot verification is claimed.
