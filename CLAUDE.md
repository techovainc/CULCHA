# CULCHA site: working notes for Claude

## Git workflow (owner's standing instruction)
- `main` is the default and deploy branch: Coolify deploys from it.
- After committing finished, tested work, **always push it to `main` as well**, without asking.
  Fast-forward only (`git push origin HEAD:main`); if main has moved, merge it in first. Never force-push main.

## Editing the site
- `site/` is the static site served by nginx (see `Dockerfile`, `nginx.conf`).
- Site edits live in `scripts/customize.py` (+ `scripts/*.css|js`, `scripts/art`, `scripts/assets`), so they
  survive a re-clone: change those, then run `npm run customize` (safe to re-run).
