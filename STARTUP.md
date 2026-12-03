# Run BudgetBites locally

[Overview](README.md) · [Testing](TESTING.md)

## 1. Get the code

Requires Git and Python 3.11 or newer (3.12 recommended). Node.js 20+ is optional for browser tests. Run commands from the repository root; `make` is not required.

For a new clone:

```bash
git clone --branch KS_Work https://github.com/ethanKlose/CS4501-Startup-0-elbaum.git KS_LLM
cd KS_LLM
```

If you already have the repository, open its folder and skip cloning. Keep existing `.env` and database files.

## 2. Install and start

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp -n .env.example .env
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Windows — Git Bash

```bash
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
cp -n .env.example .env
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If your Python installation uses another supported version, adjust the `py` selector. In Command Prompt, use backslashes and `if not exist .env copy .env.example .env` instead of `cp -n`.

Open [BudgetBites](http://127.0.0.1:8000), register an account and complete Preferences. Startup runs migrations automatically. Stop with **Ctrl+C**. On later launches, only the server command is needed. After updating styles, hard-refresh with **Command+Shift+R** or **Ctrl+Shift+R**.

An optional development account is created by `python -m scripts.seed` from an activated environment: `demo@platejoy.dev` / `demo-password`. This is not a Google account; production mode does not create it.

## 3. Local configuration

Edit ignored `.env`; never paste secrets into issues or commit them. Copying `.env.example` with `cp -n` preserves an existing file.

```env
SECRET_KEY=replace_with_a_locally_generated_random_value
DATABASE_URL=sqlite:///./platejoy.db
TIMEZONE=America/New_York
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

Generate a session secret with `.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(48))"` (Windows: replace the executable with `.venv/Scripts/python.exe`). Keep an existing stable secret unless deliberately rotating it; changing it signs users out.

Leave both provider keys blank for offline planning. To enable AI, set one provider key and an account-supported model (`OPENAI_MODEL` or `ANTHROPIC_MODEL`); OpenAI takes precedence if both keys exist. An OpenAI key does not authenticate Anthropic, Google or Kroger. Restart after editing `.env`.

### Pickup fulfillment

Register a local BudgetBites account, then add its exact email:

```env
HARVEST_OPERATOR_EMAILS=student@example.com
```

Restart and sign into that account. Open [Local Harvest](http://127.0.0.1:8000/local-food) to order, or [Fulfillment](http://127.0.0.1:8000/local-food/fulfillment) to pack, mark ready and verify collection codes. Multiple operator emails may be comma-separated; access is denied by default.

Orders have saved dates/prices/quantities, capacity checks and cancellation history. Selecting or collecting a share does not create pantry stock automatically. Add collected ingredients only after explicitly confirming physical ownership. Keep `SECRET_KEY` stable because pickup codes depend on it. The prototype does not charge or dispatch suppliers.

## 4. Optional integrations

Generate an encryption key locally:

```bash
.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Use the Windows executable equivalent when needed. Keep encryption keys private and stable with database backups; changing them requires reconnection and may leave previous calendar events behind.

### Google Calendar

1. In [Google Cloud Console](https://console.cloud.google.com/), enable Calendar API and configure the OAuth consent screen. Add your connecting Google account as a test user when the app is in Testing.
2. Create a **Web application** OAuth client with this exact authorized redirect: `http://127.0.0.1:8000/integrations/google/callback`.
3. Add to `.env`:

```env
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/integrations/google/callback
GOOGLE_TOKEN_ENCRYPTION_KEY=your_generated_fernet_key
```

Restart, sign into BudgetBites, open **Connected apps**, connect Google and grant consent, then sync the current week. Sync again to check duplicate prevention. This is one-way explicit sync; calendar edits do not update the meal plan. Local and Google account emails can differ. Calendar-file export works without OAuth. [Official OAuth reference](https://developers.google.com/identity/protocols/oauth2/web-server).

### Kroger

Register an application through the [Kroger Developer Portal](https://developer.kroger.com/) with the available public Products, Locations and Cart APIs. Register `http://127.0.0.1:8000/integrations/kroger/callback`; the adapter requests `product.compact` and `cart.basic:write`.

```env
KROGER_CLIENT_ID=your_client_id
KROGER_CLIENT_SECRET=your_client_secret
KROGER_REDIRECT_URI=http://127.0.0.1:8000/integrations/kroger/callback
KROGER_TOKEN_ENCRYPTION_KEY=your_generated_fernet_key
```

A blank Kroger encryption key reuses `GOOGLE_TOKEN_ENCRYPTION_KEY`. Restart, connect a shopper account in Connected apps, then choose a store, search/match products and review package counts before confirming cart transfer. Developer, shopper and BudgetBites emails can differ. Inspect labels, substitutions and the final cart at Kroger before buying.

Cart additions are additive. If a transfer times out or has an uncertain result, inspect the cart before acknowledging recovery or starting another review. The app does not process checkout/payment or mark cart additions as purchased groceries. Provider access and live OAuth acceptance depend on your registered account.

### Instacart and email

Instacart list-link handoff requires your own developer access: set `INSTACART_API_KEY` and `INSTACART_ENV=development` (or `production` for approved production access). An app key from another provider cannot substitute. The adapter creates a shopping-list link, not an order. [Official endpoint documentation](https://docs.instacart.com/developer_platform_api/api/products/create_shopping_list_page).

Password recovery writes to a private `.local-mail` outbox in development when SMTP is absent. For real delivery, configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USERNAME` and `SMTP_PASSWORD` from `.env.example`.

## 5. Troubleshooting and deployment

| Symptom | Action |
| --- | --- |
| Demo/offline banner despite adding a key | Check the correct variable in `.env`, save and restart from the repository root. |
| Provider 401 | Check key/provider pairing and project access; never share the key in logs. |
| Calendar/Kroger setup needed | Verify every required credential, redirect and encryption key; restart. |
| Fulfillment 403 | Register/sign in with an email listed in `HARVEST_OPERATOR_EMAILS`, then restart. |
| Port 8000 occupied | Stop the other server. Changing the port also requires matching OAuth redirect settings. |
| Merge conflicts | Resolve before running; preserve your `.env` and data. Do not force-reset or delete the database. |
| Schema/migration error | Back up the database and inspect the error. `python -m alembic upgrade head` applies migrations; do not use `make reset` as an upgrade. |

`docker compose up --build` is optional; the compose file uses a persistent volume. Never use `docker compose down -v` when preserving data. Production configuration requires `APP_ENV=production`, an HTTPS `PUBLIC_BASE_URL`, a random session secret and appropriately configured provider applications. Local setup is not a claim of production readiness.

## Deploying a layout-only update

The phone/tablet stylesheet needs no new environment variables, migrations or front-end build step. In the existing local repository, switch to `Final_Demo`, merge the supplied update, then push to your fork:

```bash
git switch Final_Demo
git push demo Final_Demo
```

If Render Auto-Deploy is enabled for that branch, it deploys the new commit. Otherwise use Manual Deploy → Deploy latest commit. Keep the current PostgreSQL connection and environment settings. Check the hosted URL on a phone after deployment; existing hosted accounts and data stay in the same database.
