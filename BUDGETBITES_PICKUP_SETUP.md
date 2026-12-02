# BudgetBites: working pickup prototype

## Install
Download BudgetBites_Pickup.bundle directly to Downloads. This is a complete-history bundle, so no earlier download is needed.

In the existing repository, commit/stash any unfinished changes, then:
```
git switch KS_Work
git fetch "$HOME/Downloads/BudgetBites_Pickup.bundle" ks-local-food-pivot
git merge --no-edit FETCH_HEAD
```

Restart the app; startup automatically applies migration 0003, adding order/coordinator tables. Existing users, meal plans, credentials and pantry data are retained. Back up your existing database as usual; do not delete or rename it.

macOS:
```
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Windows Git Bash:
```
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Enable fulfillment access
Add your registered BudgetBites email to ignored `.env`:
```
HARVEST_OPERATOR_EMAILS=your_registered_email@example.com
```
For multiple operators, separate emails with commas. Restart the server. Operator access is denied by default and cannot be granted by a form or browser parameter. Use a separate operator account when demonstrating customer versus fulfillment roles.

## Walkthrough
1. Sign in as a customer. Open http://127.0.0.1:8000/local-food and add shares.
2. Review the bag, choose Saturday 10–11 AM or 11 AM–noon, and confirm the order.
3. See the permanent reference, pickup code, date, total and status under Your orders. Repeating an identical confirmation returns the existing order rather than duplicating it.
4. Open http://127.0.0.1:8000/local-food/fulfillment while signed into an authorized operator account.
5. Start packing, then mark ready. The customer's order page now shows Ready; refresh to see updates (no push notifications are claimed).
6. Enter the customer's code on the fulfillment page to complete collection. Alternatively, the authenticated owner can confirm collection with the code once the order is ready.
7. The customer can explicitly acknowledge physical ownership and add the collected quantities to their pantry. This action is idempotent; confirmation alone and collection alone never create food inventory.
8. Customers can cancel reserved, packing or ready orders. Cancellation preserves history and releases stock/window capacity. Collected orders cannot be cancelled.

Changing the bag no longer erases existing orders. Completed orders keep immutable item, quantity and price snapshots. To change a confirmed order, cancel it and place a new one.

## What is real in the prototype
- Database persistence, order history, totals, codes, account permissions, operator preparation, collection, cancellation and explicit inventory receipt.
- Atomic shared capacity/stock checks with a database-backed coordinator lock, across users/workers on the same database.
- 24 orders per pickup window and per-share stock caps from the fixture catalog. These limits are configuration fixtures, not supplier stock.
- Actual distinct-account group counts from non-cancelled orders; seeded members no longer appear in the UI.
- Friday 6 PM cutoff in TIMEZONE. After cutoff, bookings move to the following Saturday. Historical orders retain their original date.

## What still needs partner operations
A single top-level prototype banner identifies the sandbox. Repeated “illustrative”, “proposed” and demo-only button wording has been removed. Unverified comparative savings were removed rather than presented as verified discounts. Actual local organizations remain informational links; inventory, prices and collection locations are not represented as authorized supplier commitments.

No money is charged and no request is sent to a farmer or pickup operator. Physical collection locations, supplier agreements, inventory feeds and payment/refund procedures must be established separately. The code does not invent these facts. Pickup codes use SECRET_KEY: keep that key stable during a demonstration; rotation changes codes. Only the owner sees their code; fulfillment operators verify the code presented to them.

If any matching pantry ingredient has an unknown quantity, set that quantity first before adding a received order. Pantry capacity remains 200 items. Collection and receipt use separate actions to avoid silently creating stock.

## Verification
See PICKUP_VALIDATION.md for the completed checks and limitations.
