# BudgetBites clean harvest cards

## Install
Save BudgetBites_Clean_Harvest.bundle directly into Downloads. From your existing repository:

```bash
git switch KS_Work
git fetch "$HOME/Downloads/BudgetBites_Clean_Harvest.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

Restart the server and hard refresh (Command+Shift+R on macOS). This is a complete-history bundle including the previous updates. No new keys, dependencies, migrations, or database resets are required by this change.

## Layout correction
The old sprite/SVG presentation is removed. Each card now has a normal image in a dedicated, non-shrinking 3:2 frame. The image is positioned inside its own clipped frame, with the text in a separate opaque body. Images cannot determine the size of or paint through the text section. The hero also uses a standalone photo.

One authoritative harvest stylesheet replaces accumulated overrides. The card grid uses two columns on desktop and one on narrow screens. Titles, descriptions, quantities, prices and controls have consistent spacing. Descriptions reserve a modest consistent height on desktop; quantity/button controls use a two-column grid. Repeated branding is replaced by a small category label. The filter, ten share options, bag, order totals, dietary checks and pickup flow are retained.

The stylesheet link is versioned (`harvest.css?v=photo-cards-2`) so a cached old sheet does not override the new structure.

## Photos
Six separate, coordinated concept product photos replace the ten-panel illustration sheet. They are generated images, not actual vendor or farm photography. They use warm neutral studio backgrounds, clean trays, consistent lighting and no branding. Similar shares reuse an appropriate category photograph; listed ingredients remain authoritative.

Final assets (900 x 600 WebP, each below 100 KB):
- app/static/images/harvest/vegetables.webp
- app/static/images/harvest/roots.webp
- app/static/images/harvest/eggs.webp
- app/static/images/harvest/chicken.webp
- app/static/images/harvest/plants.webp
- app/static/images/harvest/mushrooms.webp

Total image payload is about 330 KB. Card images load lazily and preserve their natural aspect ratio. The original image sheet is no longer in the current source tree.

## Generation provenance
Built-in image generation was used, without the user's application API key. Each photo used this prompt with its subject substituted:

“Use case: product-mockup. Create ONE standalone premium grocery product photograph for a BudgetBites harvest card, landscape 3:2 composition. Subject: [SUBJECT]. Minimal warm pale stone studio background, soft diffused daylight, neutral realistic colors, subtle natural shadows. Eye-level three-quarter overhead food photography. Entire product fully visible and centered in middle 65 percent with generous breathing room on all sides, simple clean ecommerce styling. Consistent camera, lighting and background across a cohesive product range. No collage, no grid, no illustration, no text, no logos, no watermark, no people. This is a generic concept product photograph, not an actual farm or merchant.”

Subjects:
- Vegetables: a tidy small kraft produce tray containing kale, carrots and a whole butternut squash.
- Roots: a tidy small kraft produce tray containing clean potatoes, beets, carrots and sweet potatoes.
- Eggs: an open clean kraft carton holding six brown eggs, with two white eggs beside it.
- Chicken: a clean sealed clear-lidded unbranded kraft food tray of boneless chicken breast, with a small sprig of greenery beside it; no butcher scene.
- Plants: a small unbranded compostable tray with neatly sliced tempeh and a small ceramic bowl of shelled green edamame.
- Mushrooms: a small kraft tray with fresh cremini mushrooms and a neatly arranged handful of spinach leaves.

## Verification and limits
73 targeted tests passed:
```
python -m pytest tests/test_budgetbites_harvest.py tests/test_harvest_pickup.py tests/test_notice_summary.py tests/test_local_food_pivot.py -q
```
The photo route check loads all eleven image elements (ten cards plus hero), verifies the six local WebP responses and their size limits, and checks accessible image metadata. Tests cover bag, fulfillment, receipt, grouping and dietary behavior. All templates parse and git whitespace checks pass. Text-based group count assertions were updated for the shorter labels; membership calculation is unchanged.

Visual browser verification was attempted but could not be completed: the local Chromium launcher points to a missing executable, and the separate cloud browser cannot connect to the execution environment's local preview server. No screenshot or complete-suite pass is claimed. Check the page at desktop and phone widths after installation.
