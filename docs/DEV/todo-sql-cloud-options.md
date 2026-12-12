# todo-sql: cloud hosting options

Written 2026-12-12 while planning the graph-store change `app-graph__deploy-todo-sql-cloud`. **Chosen: B (Fly.io or
Railway, one machine and a volume).** The others are kept here so a later switch is a known path. Prices and free tiers
change: check them when you sign up. Figures below are rough orders of magnitude, not quotes.

## What fixes the choice

| Fact (from the code) | Consequence |
|---|---|
| One SQLite file, `todos.db`, opened by relative path; migrations run at server start | Needs a persistent disk and exactly one running instance (one writer) |
| FTS5 search and about 40 triggers (activity history, search index) in the migrations | Moving to Postgres is a database-layer port, not configuration |
| `APP_SECRET_KEY` from the environment; random key if unset | Fine for the cloud; a deployed server should refuse to start without it |
| CORS allows only `http://localhost:5173` (before the deploy change) | Must become configurable |
| Web frontend reads `VITE_API_BASE_URL` at build time | The web app is built per environment and can be hosted as static files |
| Mobile reads `EXPO_PUBLIC_API_URL`; release builds need `https://` | The deployed API must have a real certificate |
| Admin Data page exports and imports everything as JSON | A database-neutral way to move data between any of the options |

## The options

```
                         upkeep   cost/mo        SQLite fits   scales out   notes
A. Small VM + Docker       medium   ~$4-6          yes           no           you patch the OS; Caddy gives HTTPS
   + Caddy
B. Fly.io / Railway        low      ~$0-7          yes (volume)  no           CHOSEN. One machine, one volume, one region
C. Cloud Run / App Runner  low      pay per use    NO            yes          ephemeral disk; only with a networked DB
   / Container Apps
D. Managed Postgres        low-med  ~$0-15         n/a           yes          needs the database-layer port (below)
   + any container host
```

### A. Small VM with Docker and Caddy
- **Where:** Hetzner, DigitalOcean, Lightsail, Google e2-micro, Oracle free tier.
- **How:** the same Docker image as B, `docker compose` with a volume, Caddy in front for automatic HTTPS, Litestream
  for backups, `unattended-upgrades` for the OS.
- **Pros:** cheapest, fully portable, no vendor features to unlearn. **Cons:** you own the server (patching, firewall,
  disk full, reboots).
- **Pick it when:** the host's price rises, or you want several apps on one box.

### B. Fly.io or Railway, one machine and a volume (chosen)
- **How:** Dockerfile, `fly.toml` (one machine, volume at the database path, health check on `/health`, no autoscale),
  secrets in the host's secret store, certificate and domain handled by the host.
- **Pros:** HTTPS and deploys with little upkeep; the volume keeps SQLite as it is. **Cons:** one machine and one
  region; short downtime per deploy; the volume is a single point of failure, so backups matter.
- **Railway instead of Fly:** the same image, a volume and variables in its dashboard; swap is a configuration change.

### C. Serverless containers (Cloud Run, App Runner, Azure Container Apps)
- Disks are ephemeral and instances scale out, so a SQLite file would be lost or split. **Not usable** unless the
  database moves to a networked one (D). Keep in mind only for that future.

### D. Managed Postgres with any container host
- **Where:** Neon, Supabase, RDS, Cloud SQL. Free tiers exist for small use.
- **What it takes (the database-layer port):**
  1. Replace `sqlite3` access with a Postgres driver; `sqlite3.Row` and `PRAGMA foreign_keys` go away.
  2. Replace `PRAGMA user_version` migration tracking with a version table; port the numbered SQL files
     (`AUTOINCREMENT`, date functions and `INSERT OR ...` forms differ).
  3. Port the search index (FTS5 in `007_search.sql` and later) to Postgres full-text search.
  4. Port the triggers (activity history, search upkeep) to PL/pgSQL or move that logic into the application.
  5. Move the data with the admin JSON export and import, which is database-neutral.
- **Gain:** more than one instance, managed backups and point-in-time restore. **Cost:** a project of its own;
  do it only if usage outgrows one SQLite machine.

## Where each piece goes

| Piece | B (chosen) | If you switch |
|---|---|---|
| Backend | Fly.io machine + volume, `api.<domain>` | A: VM + Caddy. Railway: same image. D: any container host |
| Web app | Cloudflare Pages or Netlify, `app.<domain>` | Any static host, or the VM's Caddy |
| Mobile | `EXPO_PUBLIC_API_URL=https://api.<domain>` | Change the variable and rebuild |
| Backups | Litestream to R2/B2, plus admin JSON export | Same; D uses the database's own backups |
| Secrets | host secret store | VM: environment file readable only by the service |

## Switching hosts (B to A, or Fly to Railway)

The deploy files are a Dockerfile and environment variables, so the move is mostly copying data and repointing DNS.

1. Stop writes (scale the old machine to zero, or put the app in maintenance by stopping it).
2. Take a last backup: `litestream restore` from the object storage, or download `todos.db` from the volume, or use the
   admin **Data** page export.
3. On the new host: deploy the same image, mount a volume at `DATABASE_PATH`, set `APP_ENV=production`,
   `APP_SECRET_KEY` (use the same value so signed-in sessions survive; otherwise users sign in again),
   `CORS_ORIGINS`.
4. Put the database file on the new volume (or import the JSON export into the empty database after creating its
   first account; import replaces everything, accounts included).
5. Check `https://<new host>/health`, sign in on the web app and the phone.
6. Point `api.<domain>` at the new host; keep the old one stopped for a week before deleting it and its volume.

## Open choices to confirm at deploy time

- Fly.io or Railway, after comparing the current free tier and volume pricing.
- Backup storage: Cloudflare R2 or Backblaze B2.
- Static host for the web app: Cloudflare Pages or Netlify.
- Domain names: `api.<domain>` and `app.<domain>` are the defaults.
