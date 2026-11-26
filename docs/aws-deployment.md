# MetroGoose - Hosting on AWS (phase 2)

Not built yet. The app is already shaped for it: every setting is an environment variable, both halves have a Dockerfile, the API has a health check, and migrations run on start.

## Target

| Piece | Service | Notes |
|---|---|---|
| API | App Runner or ECS Fargate | `backend/Dockerfile`. Runs `migrate`, `seed`, then uvicorn. Health check `/api/health` |
| Web | S3 + CloudFront | `npm run build`, upload `dist/`. CloudFront sends `/api/*` to the API, so the cookie stays same-origin |
| Database | RDS PostgreSQL 16 | Smallest instance is plenty. Automated backups on |
| PDFs | S3, private bucket | Needs the S3 storage backend (below) |
| Secrets | Secrets Manager or SSM | `SECRET_KEY`, database password, `ANTHROPIC_API_KEY` |
| HTTPS | ACM certificate on CloudFront | Required: the session cookie must be `Secure` |

## Settings to change

| Variable | Value on AWS |
|---|---|
| `DATABASE_URL` | the RDS endpoint |
| `COOKIE_SECURE` | `true` |
| `CORS_ORIGINS` | your domain (only needed if the web app is not behind the same domain) |
| `STORAGE_BACKEND` | `s3` once built |
| `SECRET_KEY` | a new long random value |
| `SEED_USERS`, `SEED_PASSWORD` | set for the first start, then remove and change the passwords |

## Work still to do

1. **S3 storage.** `backend/app/services/storage.py` has three functions (`save`, `read`, `exists`); add an S3 version behind `STORAGE_BACKEND=s3`.
2. **Login hardening before it is public.** Rate-limit `/api/auth/login`, and consider a second factor: this is your bank data.
3. **Move the data.** `pg_dump` locally, restore into RDS, and copy `data/` to the bucket.
4. **Backups.** RDS snapshots plus S3 versioning; restore once to prove it works.
5. **Pipeline.** Build and push the images and the web bundle from GitHub Actions.

Rough cost for one household: an RDS micro instance, the smallest App Runner service and a few cents of S3 and CloudFront.
