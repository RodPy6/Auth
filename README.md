# Auth

The central authentication service of **[nikiforos.vip](https://nikiforos.vip)**. Every app on the platform (chatbot, URL shortener, admin panel, downloads…) relies on it for sign-up, login and user information.

A centralized authentication system let me expand faster and avoid repeating code across all my apps. It also protects my databases from being spam-queried by bots, and it was a good way to practise REST APIs between my apps.


![Login page](screenshots/login.png)

## How it fits in the platform

- Users sign up and log in here, at `nikiforos.vip/auth`.
- On login, Auth stores the `user_id` in a **signed session cookie** shared across all subdomains, so one login works everywhere.
- Other apps never touch the users database. When they need more than "is this user logged in?", they call Auth **server-to-server**, forwarding the user's cookie:

| Endpoint | Used by | Returns |
|---|---|---|
| `GET /api/admin/check_if_is_admin` | AdminSuperpowers, ServerUptimeMonitor | `200` admin · `403` not admin · `404` user no longer exists |
| `GET /api/admin/return_user_count` | AdminSuperpowers | number of registered users |
| `GET /api/the_detective/give_info` | TheDetective | the logged-in user's email |
| `GET /api/download_my_apps/give_user_role` | DownloadMyApps | the user's role (`user`, `trusted`, `admin`) |


### What a user sees vs. what an admin sees

The same home page, rendered by role. The **Admin** button only appears for admins.

| User | Admin |
|---|---|
| ![Home page as a user](screenshots/home-user.png) | ![Home page as an admin](screenshots/home-admin.png) |

## Features

- **Sign-up** with email verification (8-digit code, valid for 5 minutes)
- **Login / logout**
- **Password recovery** by email code, without revealing whether an account exists for that email
- **Password change** for logged-in users
- **Account deletion across services**: the user is deleted first, then Auth asks each app to erase its data. If one fails, the user id and the failed stage are recorded in `incomplete_deletions`, so the deletion can be resumed from that point.
- **Bot protection** on sign-up with Cloudflare Turnstile

## Security design

| What | How |
|---|---|
| Passwords | `bcrypt` with a per-password salt. Length checked against bcrypt's 72-byte limit. |
| Email addresses | Stored **encrypted** (Fernet) and looked up through an **HMAC-SHA256** hash, so the database never holds a plain email but can still find a user by email. |
| Verification codes | Generated with `secrets`, stored only as an HMAC hash, compared with `hmac.compare_digest`, expire after 5 minutes. |
| Login timing | If the email doesn't exist, a **dummy bcrypt check** still runs, so response time doesn't reveal which emails are registered. |
| Brute force | Per-user **rate limiting** on login, registration and recovery: 5 failed attempts block that action for 5 minutes. |
| Cleanup | MariaDB **scheduled events** delete expired tokens and unverified sign-ups. |
| Sessions | Signed cookies with `Secure` and `SameSite=Lax`. |
| Secrets | All keys and passwords come from environment variables; nothing is committed (repo scanned with gitleaks). |

## Project structure

```
auth_flask.py        Flask routes, error handlers, session checks
auth_db.py           All database queries (users, credentials, tokens, rate limiting)
security.py          bcrypt, Fernet, HMAC helpers
validators.py        Input validation (email, password, ids, tokens, text)
email_messages.py    Sends verification / recovery codes over SMTP
central_intelligence.py   Reads shared platform settings (theme, landing page)
unimportant_feature.py    Fun fact on the home page (cosmetic only)
set_up.py            Creates the tables and scheduled events
exceptions.py        Custom exceptions mapped to Flask error handlers
```

## Running it

Requires Python 3, MariaDB/MySQL with the event scheduler enabled, and an SMTP account.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

set -a && . ./.env && set +a
python set_up.py
gunicorn -w 2 -b 127.0.0.1:5000 auth_flask:app
```

### Environment variables

| Variable | Purpose |
|---|---|
| `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Auth database |
| `CENTRAL_DB_HOST`, `CENTRAL_DB_NAME` | Shared platform settings database |
| `URL_DB_USER`, `URL_DB_NAME`, `CHATBOT_DB_PATH` | Other apps' data (account deletion) |
| `CHATBOT_URL`, `URL_SHORTENER_URL` | Internal URLs for account deletion |
| `NIKIFOROS_EMAIL`, `NIKIFOROS_EMAIL_PASSWORD`, `PERSONAL_EMAIL` | SMTP account for verification emails |
| `NIKIFOROS_FERNET_KEY` | Email encryption key |
| `NIKIFOROS_EMAIL_HMAC_KEY`, `NIKIFOROS_TOKEN_HMAC_KEY` | HMAC keys for email lookups and codes |
| `FLASK_SECRET_KEY`, `SESSION_COOKIE_DOMAIN` | Session signing, shared cookie domain |
| `TURNSTILE_PUBLIC_KEY`, `TURNSTILE_SECRET_KEY` | Cloudflare Turnstile |
| `GITHUB` | Landing page link |

> The Fernet and HMAC keys must never change once users exist: emails could no longer be decrypted or found.

## Notes

- The frontend templates are generated with AI tools and are not part of this repository.
- Planned: tests with `pytest` and CI with GitHub Actions.
