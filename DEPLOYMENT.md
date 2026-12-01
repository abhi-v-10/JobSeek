# Deploy all of JobSeek as one Vercel project

For a no-card setup without AWS, start with [FREE_DEPLOYMENT.md](FREE_DEPLOYMENT.md).

This repository is already deployed. See [live deployment status](#live-deployment-status-1-december-2026)
before following the setup instructions; do not recreate the configured services.

The React frontend, Django API, and SeekBot AI share one Vercel project and domain.
Vercel serves `frontend/dist` and routes `/api/`, `/accounts/`, `/admin/`, `/ws/`,
and `/seekbot/` to `api/index.py`. Python 3.13 and Node 24 are configured.

You still need three durable services: PostgreSQL, Redis, and private S3-compatible
storage. Vercel's local filesystem is not durable. There is no separate Django or
SeekBot hosting account to maintain. Provider costs depend on the plans you choose.

## 1. Create storage and new credentials

1. Create a managed PostgreSQL database, for example in Neon. Copy its TLS
   connection string into `DATABASE_URL`. Prefer the provider's pooled endpoint
   for web traffic and direct endpoint for migrations. Enable backups.
2. Create a managed Redis database that supports normal Redis TCP connections
   and the commands used by `channels_redis`, including sorted sets, Lua and
   blocking reads. Copy its `rediss://...` connection string into `REDIS_URL`.
   A provider's HTTPS REST endpoint is not a substitute. Test messaging against
   your chosen provider before promotion; don't assume every Redis-compatible
   serverless product supports Channels. Use a separate Redis database for previews.
3. Create a private AWS S3 bucket, or an S3-compatible private bucket. Keep public
   access blocked. Give an application credential only ListBucket on this bucket
   and GetObject, PutObject, DeleteObject on its objects. Never use AWS root keys.
   Copy the bucket name, credentials, and region into the `AWS_*` variables in
   `.env.production.example`. Set `AWS_S3_ENDPOINT_URL` only for a compatible provider.
   Downloads use signed links that expire after 15 minutes. Do not set a public
   custom domain or turn off signed URLs for resumes and message attachments.
4. Generate a **new** Django secret (run locally and copy the output to Vercel):

   ```powershell
   .\.deploy-venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

5. Obtain a Hugging Face token with only the model access needed. Set `HF_TOKEN`
   and `HF_MODEL`. Set provider spending limits and Vercel usage alerts.
6. Use fresh OAuth/SMTP credentials for deployment. The repository's older
   guidance reports historical credential exposure: revoke any previously
   committed credentials at their providers. A new commit does not erase history.

Use separate PostgreSQL databases, bucket credentials/buckets, Redis, and model
budgets for Preview and Production. Preview deployments must not write production
user data. Your local SQLite database and media folder are not automatically moved.

## 2. Import the Git repository into Vercel

1. Sign in to Vercel, choose **Add New → Project**, and import
   `abhi-v-10/JobSeek` from GitHub.
2. Set **Root Directory** to the repository root (`./`), **not** `frontend`.
3. Select **Other** as the framework preset. The root `vercel.json` supplies:

   | Setting | Value |
   | --- | --- |
   | Install | `npm --prefix frontend ci && uv venv .vercel-build-venv --python 3.13 && uv pip install --python .vercel-build-venv/bin/python -r requirements.txt` |
   | Build | `npm run build` |
   | Output | `frontend/dist` |
   | Node | 24.x |
   | Python | 3.13 from `.python-version` |

4. Keep **Fluid compute enabled**. Vercel's native WebSocket support is currently
   public beta. This app uses Django Channels with Redis; sockets reconnect and
   reload history after the function duration expires. Validate this in Preview.
5. Keep Production Branch as `main`. Review the pushed deployment branch first;
   do not merge until the checks below pass. If import triggers an initial build
   before that branch is merged, a failure on the old main commit is expected.

## 3. Add environment variables before deploying

Open **Project Settings → Environment Variables** and use
[`.env.production.example`](.env.production.example) as the complete reference.
Populate real values in Vercel, not in committed files.

Required variables:

| Variable | Value |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.production` |
| `DJANGO_SECRET_KEY` | Newly generated secret, at least 50 characters |
| `FRONTEND_URL` | `https://YOUR-PROJECT.vercel.app` (no trailing slash) |
| `DJANGO_ALLOWED_HOSTS` | `YOUR-PROJECT.vercel.app` (hostname only; comma-separated for extra domains) |
| `DATABASE_URL` | PostgreSQL TLS URL |
| `REDIS_URL` | Redis TLS TCP URL |
| `AWS_STORAGE_BUCKET_NAME` | Private bucket name |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | Bucket-scoped credential |
| `AWS_S3_REGION_NAME` | Bucket region; use your compatible provider's required value |
| `HF_TOKEN` / `HF_MODEL` | Model credential / accessible model name |

Add OAuth and email variables if you want those features. Production email uses
SMTP: configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD`, and a verified `DEFAULT_FROM_EMAIL`. Configure an SMTP
provider supported by Vercel's outbound network; test delivery and password reset.

Leave all `VITE_*` variables unset in Vercel: production browser traffic uses the
same domain automatically. `VITE_*` values are public and must never hold secrets.
Leave `DJANGO_API_BASE_URL` unset so SeekBot calls this deployment's Django API.
For protected deployment URLs, configure **Deployment Protection → Protection
Bypass for Automation**, and make its secret available as
`VERCEL_AUTOMATION_BYPASS_SECRET`. Only server-side calls use it. Do not disable
Preview protection to work around a 401. Allow the Vercel system variables
`VERCEL_URL` and `VERCEL_ENV`; Preview uses its own generated origin automatically.

Changing Vercel environment variables requires a new deployment.

The production Python dependency constraints are recorded in `requirements.lock`;
the frontend uses `frontend/package-lock.json`. Do not bypass them during deployment.

## 4. Initialize the new database explicitly

Migrations do **not** run in builds or on HTTP requests.
Set `VERIFY_DEPLOYMENT_SERVICES=1` for an explicit cloud verification build: it
checks the migrated database, Redis Channels, and a temporary private storage
object, then deletes that object. Remove the flag after successful verification. This prevents parallel
Preview builds from changing a shared schema.

From `C:\job-seek`, create an ignored file `.env.production.local` from the example
and fill it with the chosen environment's real credentials. For your first test,
use staging credentials. Keep your existing `backend/.env` unchanged.

```powershell
py -3.13 -m venv .deploy-venv
.\.deploy-venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.production.example .env.production.local
# Edit .env.production.local before continuing.
.\.deploy-venv\Scripts\python.exe scripts/manage_production.py .env.production.local check --deploy
.\.deploy-venv\Scripts\python.exe scripts/manage_production.py .env.production.local migrate --plan
.\.deploy-venv\Scripts\python.exe scripts/manage_production.py .env.production.local migrate --noinput
.\.deploy-venv\Scripts\python.exe scripts/manage_production.py .env.production.local createsuperuser
```

Use the PostgreSQL direct URL in this local file if your provider requires it for
migrations. Check the database hostname before migrating. For an existing database,
take a backup and review the migration plan first. Do not use `--fake` blindly.
The initial user migration now creates `auth_user` on a fresh database; previously
it was disabled outside tests. Already-applied migrations are not rerun.

Local accounts and uploaded files are not transferred by these commands. If you
need existing local data, plan and verify a separate database/media migration
before inviting users; never upload the SQLite file or local `.env` files to Git.

## 5. Deploy and verify a protected Preview

Open Vercel's deployment for the pushed branch. If necessary use **Create
Deployment** and select the branch. Redeploy after changing variables. A build
must finish both Vite compilation and Django `collectstatic`.

Before merging, check in a browser:

- `/`, `/login`, and a direct refresh of `/jobs` render correctly.
- `/seekbot/health/` returns service status; `/api/users/profile/` returns 401
  without a bearer token. Health alone does not test PostgreSQL, Redis, or models.
- Register staging seeker/poster accounts; login and logout work.
- Upload a small PDF resume (less than 4 MB including request overhead), verify
  parsing, download, profile picture, and an application resume snapshot.
- Verify private files cannot be fetched using an unsigned bucket URL.
- Open two browser sessions as conversation participants: messages and typing
  reach both users. Keep a chat open beyond five minutes to verify reconnect.
  An unrelated account must not receive that conversation's messages.
- Send an authenticated SeekBot message and generate its title; check persistence.
  Unauthenticated `/seekbot/chat/title` requests must return 401.
- Check password-reset email and job application email with an attached resume.
- Check Vercel function logs for errors; keep model prompts and resumes out of logs.

The request body cap is 4,000,000 bytes; larger requests receive 413. The configured
function duration is 300 seconds, subject to your Vercel plan. Model calls and
connections can still time out. Confirm your account's limits before launch.

## 6. Configure OAuth, then promote

Google authorized redirect URI:
`https://YOUR-PROJECT.vercel.app/accounts/google/login/callback/`

GitHub authorization callback URL:
`https://YOUR-PROJECT.vercel.app/accounts/github/login/callback/`

Use a separate OAuth application for staging and its exact preview callback URL;
generated preview URLs change. OAuth returns tokens in a URL fragment, which the
frontend immediately removes. Test each provider before advertising it.

Once Preview passes, review and merge the deployment branch into `main`, populate
Production variables, initialize the separate production database, and deploy
`main`. Re-run the essential checks on the production URL. Add a custom domain
only after it works; update `FRONTEND_URL`, `DJANGO_ALLOWED_HOSTS`, and provider
callback URLs to match, then redeploy.

## Rollback and future changes

Keep the previous healthy Vercel deployment. Use Vercel's rollback/promote controls
to restore it if a release fails. Code rollback does not restore PostgreSQL rows
or undo migrations; maintain backups and keep schema changes backward compatible.
Never reset the production database to fix an application deploy.

For future changes: use a branch → run checks → push → test Preview → review/merge.
Do not force-push main. Rotate exposed secrets at their providers immediately;
rewriting Git history requires separate coordination.

## Live deployment status (1 December 2026)

Production is available at https://jobseek-topaz.vercel.app. It serves the frontend,
Django, WebSockets, and SeekBot from one Vercel project. Supabase Free provides
PostgreSQL and private uploads; Upstash Free provides TLS Redis. No AWS account,
paid plan, or payment method was added.

The deployed source is on `codex/vercel-deployment`; `main` was left unchanged.
Production variables are already configured in Vercel. In particular,
`DJANGO_API_BASE_URL=https://jobseek-topaz.vercel.app/api` targets the public
production domain because Vercel protects unique deployment URLs. Django JWT
authorization still applies. Keep staging pointed at its own backend and data.

Live checks passed for database migrations in the private `jobseek` schema,
Redis Channels delivery over TLS, and private storage upload/read/signed download
with unsigned access denied. The temporary storage probe was removed. Live HTTP
checks passed registration, password login, profile read/update, authenticated
message history, and two-user WebSocket delivery. Anonymous and unrelated-user
socket connections were denied; all temporary accounts and records were removed.

SeekBot's authenticated turn and user/assistant message persistence passed, but
actual model inference is blocked: Hugging Face returned **402 Payment Required**
and requested prepaid credits or PRO. No credits, subscription, or payment method
were added. Its generic fallback reply is not a successful model response. A
working free inference provider is needed before advertising AI-generated replies.

OAuth provider credentials, SMTP delivery, resume/application workflows, and
WebSocket reconnect beyond five minutes still require feature-specific testing.
Free provider quotas and idle-project pausing apply. These checks do not establish
that every product feature is ready for real users.

For the next release, push a reviewed branch and create a deployment with the
correct environment. Wait for READY, verify its routes, then use Vercel's Promote
to Production control. Keep the previous healthy deployment for rollback. Never
attach Production secrets to a shared Preview or rerun database initialization
against a different database by accident.

## Local verification

- The frontend production build passed after fixing TypeScript build blockers.
- Compatible npm security updates completed with zero reported vulnerabilities.
- All 32 backend tests passed in a disposable SQLite test database, including six
  WebSocket tests for membership, origin, token type, and token rotation.
- `scripts/check_deployment.py` passed combined ASGI routing/health, authentication,
  AI budget, request-size, fresh migration, static collection, and remote-file
  parsing checks with dummy credentials. These do not test live cloud services.
- Django's deployment check reports the intentional HSTS preload warning. Preload
  is disabled until domain ownership and long-term HTTPS policy are settled.
- Repository-wide frontend lint still reports failures in existing UI code; it is
  not part of the Vercel build. The production build does not skip TypeScript checks.
- Cloud and live HTTP verification are recorded above. OAuth, email delivery, and
  extended deployed WebSocket reconnect have not been verified.

## References

- [Vercel Python runtime and ASGI entry points](https://vercel.com/docs/functions/runtimes/python)
- [Vercel WebSocket public beta](https://vercel.com/changelog/websocket-support-is-now-in-public-beta)
- [Vercel function payload limits](https://vercel.com/docs/errors/function_payload_too_large)
- [Django deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/)
- [Production Channels Redis layer](https://channels.readthedocs.io/en/stable/topics/channel_layers.html)
- [Private S3 storage and signed URLs](https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html)
