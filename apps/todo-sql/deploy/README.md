# todo-sql: deployment runbook

Change `app-graph__deploy-todo-sql-cloud`. Host: **Fly.io**, one machine, one volume (why, and how to switch: [docs/DEV/todo-sql-cloud-options.md](../../../docs/DEV/todo-sql-cloud-options.md)). Everything below is run from `apps/todo-sql`. Commands marked **(not yet run)** have not been run against a real account; do not trust them until the change's tasks 3.x are ticked.

## What is here

| File | Purpose |
|---|---|
| `Dockerfile` | the backend image: non-root, volume at `/data`, port from `PORT`, no secrets |
| `Dockerfile.dockerignore` | keeps databases, tests and node_modules out of the image |
| `entrypoint.sh` | fixes the volume owner, restores from the backup when the volume is empty, runs the server under Litestream |
| `litestream.yml` | continuous backup of the database file to S3-compatible storage |
| `fly.toml` | one machine, the volume, the health check, no autoscale |

## Settings (environment)

| Variable | Default | Meaning |
|---|---|---|
| `APP_ENV` | unset | `production` makes a missing or short `APP_SECRET_KEY` stop the start (the image sets it) |
| `APP_SECRET_KEY` | random per start | at least 32 bytes; **a secret**, set once and kept: changing it signs everyone out |
| `DATABASE_PATH` | `todos.db` | the SQLite file; the image uses `/data/todos.db` on the volume |
| `CORS_ORIGINS` | `http://localhost:5173` | comma-separated browser origins, e.g. `https://app.example.com` |
| `PORT` | `8080` in the image | the port uvicorn listens on |
| `LITESTREAM_REPLICA_URL` | unset | `s3://bucket/todo-sql`; unset = **no backup** (the container says so at start) |
| `LITESTREAM_ACCESS_KEY_ID`, `LITESTREAM_SECRET_ACCESS_KEY` | unset | credentials of the backup bucket (secrets) |

## Try the image locally (no cloud account)

```bash
docker build -f deploy/Dockerfile -t todo-sql-api .
docker run --rm -p 8080:8080 -v todo_data:/data \
  -e APP_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')" \
  -e CORS_ORIGINS=http://localhost:5173 todo-sql-api
curl -s localhost:8080/health          # {"status":"ok"}
```

Stop it and run it again with the same `-v todo_data:/data`: the accounts and data are still there.

## First deployment (not yet run)

1. `fly auth login`, then `fly apps create <name>` and edit `app` in `deploy/fly.toml`.
2. `fly volumes create todo_data --size 1 --region <region> -c deploy/fly.toml` (one volume; do not create a second).
3. Create the backup bucket (Cloudflare R2 or Backblaze B2) and an access key limited to it.
4. `fly secrets set -c deploy/fly.toml APP_SECRET_KEY=... CORS_ORIGINS=https://app.<domain> LITESTREAM_REPLICA_URL=s3://<bucket>/todo-sql LITESTREAM_ACCESS_KEY_ID=... LITESTREAM_SECRET_ACCESS_KEY=...`
5. `fly deploy -c deploy/fly.toml --dockerfile deploy/Dockerfile .` and `fly scale count 1` (never more than one machine).
6. `fly certs add api.<domain>`, create the DNS record Fly prints, wait for the certificate.
7. Check: `curl https://api.<domain>/health` returns 200 and `https://api.<domain>/docs` loads.
8. Open the sign-in page and register: **the first account becomes the admin**. Do this yourself straight away, before anyone else can.

## Moving the existing data (not yet run)

Either copy the file: stop the machine, `fly ssh sftp shell` and put `todos.db` at `/data/todos.db`, start it; or sign in as admin on the web app of the new server and use **Data -> Import** with an export made on the old server (this is the version-independent route).

## Backup and restore (not yet run)

Litestream copies every change to the bucket within seconds and keeps 14 days. To restore into an empty volume, delete the file and restart: `entrypoint.sh` restores the latest copy before starting the server. To restore to another folder for inspection: `litestream restore -config deploy/litestream.yml -o /tmp/restored.db <replica url>`. Also make an admin **Data -> Export** now and then: it is plain JSON that any later version can import.

## Rollback

`fly releases`, then `fly deploy -c deploy/fly.toml --image <previous image>`. Migrations only move forward and a database newer than the code refuses to start, so after a release that migrated, rolling back the code needs a restore of the database from before it (back up first, see above).

## Switching host

The image and the variables are all there is. On another host (Railway, or a small VM with Docker and Caddy) run the same image with the same variables and a volume at `/data`; point the DNS name at it.
