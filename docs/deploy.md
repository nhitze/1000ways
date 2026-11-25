<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Deployment

GitHub Actions decides whether a deploy may happen; Unicornery performs it on
the host that owns the project directory and its ports.

- `.github/workflows/deploy.yml` reuses every check workflow and lists all of
  them in `needs:`. If any check fails, no deploy is requested. The full test
  suite is part of that gate, not an optional extra.
- `staging` deploys from the `staging` branch, `main` from the `main` branch.
  Both are bound to GitHub Environments (`staging`, `production`) with required
  reviewers. The hatchery never pushes to `main` or merges a ticket itself.
- Generate the deploy token with `php artisan deploy:token <slug>` in the
  hatchery. It is stored encrypted in the hatchery's `secrets` table; copy it
  once into the `DEPLOY_TOKEN` secret of both GitHub Environments. Set
  `HATCHERY_URL` and `HATCHERY_PROJECT` as environment variables there. Never
  put the token in the repository, a compose file or a log line.
- A REST project's test suite must validate `openapi.yaml`; a deploy without a
  passing spec check is not a passing deploy.
- The hatchery records the deployed SHA and time against the environment and
  writes an audit row. A failed `docker compose up` leaves that history alone.

<!-- unicornery:standards:end -->
