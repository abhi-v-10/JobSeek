# Free deployment without AWS or a payment card

Use Vercel Hobby for the app, Supabase Free for PostgreSQL and private uploads,
and Upstash Redis Free over TLS TCP for cache and Channels. Do not add a payment
method, enable an upgrade, or select a paid trial. Stop if a provider requires a card.

Account sign-in and any required account terms must be completed by the owner.
No cloud resources have been created by this preparation.

## Supabase

Create a Free project named `jobseek` in a nearby region. Keep the database password
in your password manager. In Connect, copy the PostgreSQL **session pooler** URL
for IPv4 compatibility; use TLS. Set `DATABASE_URL` to that URL and
`DJANGO_DB_SCHEMA=jobseek`. Do not add `jobseek` to the Data API's exposed schemas.
Django owns its authentication and data access; this app does not use Supabase Auth.

In Storage, create a **private** bucket named `jobseek-media`. Generate server-side
S3 access credentials and copy the endpoint and region shown by Supabase:

```dotenv
AWS_STORAGE_BUCKET_NAME=jobseek-media
AWS_ACCESS_KEY_ID=<Supabase S3 access key>
AWS_SECRET_ACCESS_KEY=<Supabase S3 secret>
AWS_S3_REGION_NAME=<region shown in Supabase>
AWS_S3_ENDPOINT_URL=https://<project-ref>.storage.supabase.co/storage/v1/s3
AWS_S3_ADDRESSING_STYLE=path
```

These environment variable names come from Django's S3 library; they do not require
an AWS account. Supabase's S3 keys bypass storage RLS and must stay server-side.
Signed downloads and the private bucket remain enabled.

Before running the migration steps in DEPLOYMENT.md, run:

```powershell
.\.deploy-venv\Scripts\python.exe scripts/manage_production.py .env.production.local init_deployment_schema
```

## Redis

Use Upstash Free and copy the **TLS Redis TCP** connection URL (`rediss://...`)
into `REDIS_URL`. Do not use the REST URL. Run a real two-user messaging test before
launch; the REST API does not support the blocking commands Channels uses.

Redis Cloud's 30 MB Free plan does not include TLS, so it is not the selected
deployment option. Do not transmit credentials or private chat data over plaintext
Redis to work around this limitation.

## Vercel and free limits

Connect the Git repository and follow DEPLOYMENT.md using the values above.
Use the Hobby plan and the generated `.vercel.app` domain. Hobby is intended for
personal, non-commercial projects. No paid domain is required.

At the time of preparation, Supabase Free lists 500 MB database storage and 1 GB
file storage, and may pause projects after one inactive week. Upstash Free lists
250 MB and 500,000 commands per month. Quotas may change. Persistent WebSocket
connections consume Redis commands, so this is a small demo deployment, not an
unlimited service. Model inference also has a separate free quota; a hosting plan
does not make Hugging Face model calls unlimited or guarantee access to a model.

No paid subscription was selected. The live database, Redis messaging, and private
storage checks passed; see DEPLOYMENT.md for the current verification status.
Keep Preview isolated
from production data; Supabase allows only two active Free projects and Upstash
allows one Free Redis database per account. The deployment configuration separates
Preview/Production Redis keys automatically; set `REDIS_KEY_PREFIX` if you need a
custom namespace. Keep separate PostgreSQL projects and storage credentials.

Sources: [Supabase pricing](https://supabase.com/pricing),
[Supabase S3](https://supabase.com/docs/guides/storage/s3/authentication),
[Redis Cloud TLS](https://redis.io/docs/latest/operate/rc/security/database-security/tls-ssl/),
[Upstash pricing](https://upstash.com/pricing/redis),
[Vercel Hobby](https://vercel.com/docs/plans/hobby).
