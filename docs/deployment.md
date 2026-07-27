# Deployment

Meterboard intentionally does not provision billable infrastructure from source control.

## 1. Supabase

1. Create a dedicated project.
2. Apply `supabase/migrations/202607260001_initial.sql` with the SQL editor or CLI.
3. Use the pooled Postgres connection string as `DATABASE_URL`.

## 2. Secrets with Doppler

Create a `meterboard` Doppler project with `dev`, `stg`, and `prd` configs. Populate the variables shown in both `.env.example` files. Generate the credential key with:

```bash
python -c 'import base64,os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())'
```

Never reuse the key for another product. Rotation requires decrypting and resealing every stored credential envelope.

## 3. WorkOS

Create a dedicated WorkOS application. Configure the production redirect URI, copy its issuer/client values into Doppler, and never reuse another product's WorkOS environment.

## 4. API on Render

Connect the public GitHub repository and apply `render.yaml`. Inject secrets from Doppler or Render's secret environment UI. Verify `/healthz` before enabling frontend traffic.

## 5. Web on Vercel

Import the repository with Root Directory `apps/web`. Set `NEXT_PUBLIC_API_URL` to the verified Render URL and configure AuthKit variables. Deploy, then add the Vercel URL to `CORS_ORIGINS` and WorkOS redirect URIs.

## Verification

```bash
curl -fsS https://API_HOST/healthz
curl -fsS https://API_HOST/v1/providers | python -m json.tool
curl -fsS https://WEB_HOST/ >/dev/null
```
