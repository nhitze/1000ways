# 1000ways — Working Plan

`/home/kojote/1000ways` is the bilingual bottle-opener discovery site for the
archive *1000 Arten ein Bier zu öffnen*. It is served from a containerised nginx
(`compose.yaml`, Compose project `1000ways`, host port 8100) and is reachable at
<https://bottle.pked.de> and <http://192.168.0.77:8100>. Unicornery tracks it as
an adopted project.

The site is a generated static bundle. `scripts/*.py` write `index.html`, the
`methode/` pages, `sitemap.xml`, `robots.txt` and `llms.txt` from
`data/methods.json`; nothing is served dynamically.

## Next

- [ ] Put the directory under version control: `git init` plus a first commit,
      with `.env` git-ignored. Standards re-apply, CI and any future rollback all
      assume a repository, and the directory is currently untracked.
- [ ] Re-run `php /home/kojote/unicornery/artisan standards:reapply 1000ways --commit`
      once the repository exists, so the house standards (`AGENTS.md`,
      `.editorconfig`, lint-in-CI) land and are committed.
- [ ] Update `README.md`: the "Run it" section still describes
      `python3 -m http.server 8000`. Document `docker compose up -d` and the
      `LAN_IP` / `APP_PORT` variables the compose file expects.
- [ ] Move the Unicornery project out of `draft` to the state that means
      "running": the container is healthy and the public URL serves.
- [ ] Add a CI job that runs `python3 scripts/check_site.py` over the generated
      output, per the `lint-in-ci` standard.
- [ ] Retry `python3 scripts/classify_sources.py` when stuff.twoday.net is
      reachable again; it resumes from its cache and stops on repeated errors.

## Open questions

- [x] Whether the `art/` SVG experiments ship with the site or stay as design
      references: blueprint is the chosen direction, and the two blueprint SVGs
      are live on methods 019 and 033 as a visual test. The minimal and cartoon
      samples remain design references only.
- [x] What to do with photo-only archive posts: use original SVG blueprint
      illustrations instead of inventing prose or mining comments. Comments stay
      out. Blueprints are labelled as our drawings, not archive photos.
- [ ] Which entries are photo-only. `scripts/classify_sources.py` does a gentle,
      resumable read-only pass and caches results in
      `data/source-classification.json`; the first burst exhausted the archive's
      tolerance and it is currently refusing connections. Retry later.
- [ ] Whether to roll the blueprint style out beyond the photo-only entries.
- [ ] Whether the build (`gen_data.py` then `build_site.py`) becomes a Unicornery
      job, or stays a manual step run before deploying.
