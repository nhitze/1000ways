# F* hat jemand einen Flaschenöffner?

*"F\* does anyone have a bottle opener?"*

A small, fully client-side, bilingual (German/English) discovery layer for the
historical archive **“1000 Arten ein Bier zu öffnen”**
(<https://stuff.twoday.net/>). It helps someone with a beer but no bottle opener
find a nearby tool and read a short method card. It keeps a light tone while
clearly separating “doable”, “fiddly” and archive-only curiosities.

- 1,001 methods, each a lightweight reference card
- search across German title, English title, aliases and summary
- filters: setting, difficulty, “safe only”
- “Überrasch mich / Surprise me” random method
- DE/EN toggle in the header: default shows both languages, `DE` or `EN` shows
  one, clicking the active button again restores both (saved in `localStorage`)
- favourites and recently viewed in `localStorage`
- risk levels: `Machbar / Doable`, `Fummelig / Fiddly`,
  `Nur fürs Archiv / Archive-only` — each non-doable card has a small
  `Warum? / Why?` tooltip with a specific reason

The original archive remains the canonical destination for full text, photos
and comments. Every method links back to its source entry. No source prose or
photos are copied or hot-linked.

## Run it

The site is static; nginx serves it from a container. The checked-in
`compose.yaml` mounts the repository read-only and maps `${LAN_IP}:${APP_PORT}:80`.
With the supplied `.env` (`LAN_IP=192.168.0.77`, `APP_PORT=8100`):

```bash
docker compose up -d
# http://192.168.0.77:8100/ — public URL: https://bottle.pked.de
docker compose ps
docker compose down          # stop it again
```

Unicornery tracks this directory as the adopted project `1000ways` and owns the
port reservation; don't change the port here without updating it there too.
`.env` is deliberately git-ignored.

For a quick local check without Docker, any static file server also works:

```bash
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Rebuild the site

Everything is generated from `data/methods.json`:

```bash
python3 scripts/gen_data.py     # regenerate data/methods.json from the rules
python3 scripts/build_site.py   # write index.html + 1001 method pages + sitemap/robots/llms.txt
python3 scripts/check_site.py   # dependency-free sanity checks
```

The live site is <https://bottle.pked.de>. `SITE_URL` controls the origin used
for canonical links, JSON-LD, `sitemap.xml`, `robots.txt` and `llms.txt`
(default `https://bottle.pked.de`); `LASTMOD` sets the sitemap date:

```bash
SITE_URL=https://bottle.pked.de LASTMOD=2026-11-18 python3 scripts/build_site.py
```

### Language switch

The header has `DE · EN` buttons. On a fresh visit both languages are shown,
as before. Clicking `DE` hides every `.lang-en` span via `html[data-lang="de"]`;
clicking `EN` hides every `.lang-de` span. The separator between the two
(`.lang-sep`) disappears too, so single-language text never ends in ` / `.
Clicking the active button again returns to the bilingual view. The choice is
stored under `fo_lang_v1`; the `Warum? / Why?` tooltip, the search placeholder
and the `<html lang>` attribute follow the same setting. Static HTML and
server-rendered rows have no
`data-lang` attribute, so with JavaScript off both languages remain visible;
the CSS only hides content once a single language is explicitly selected.
The same spans are generated for client-side rows, surprise/favorites views,
badges and the method pages, so the toggle keeps working after navigation.

## Layout

```
index.html                 home / tool picker (first 50 methods server-rendered)
methode/<number>-<slug>/    one crawlable page per method (1,001 of them)
styles.css, app.js          shared, framework-free
data/methods.json           the dataset (1,001 methods)
data/source-list.json       scraped archive index (German titles + source URLs)
art/                        original SVGs; blueprints live on 019/033 (see below)
scripts/                    data generator, site builder, checks
sitemap.xml, robots.txt, llms.txt
```

## Illustrations

**Blueprint is the chosen art direction**, currently a live visual test on two
method pages: `019-schere` and `033-feuerzeug`. The SVGs live in `art/` and are
served from `/art/...` by the nginx root mount; the builder only adds a figure
for the method ids listed in `ILLUSTRATIONS` in `scripts/build_site.py`.
Captions are bilingual and respect the DE/EN switch; the SVG `alt` text holds
both languages. No-JS visitors see the figure and both caption halves.

`art/examples.html` shows four hand-authored SVG samples: two **blueprint**
cards, one sparse line-art card and one original deadpan three-panel cartoon.
They are drawn from scratch — no archive photos, no tracing, no borrowed
characters, no CC0/AI assets. The blueprint style uses the existing
paper/ink/gold palette with a faint grid, callouts and a title block, so it can
be generated per method later without touching the archive. Site-wide rollout
is deliberately deferred until the two-page test has been judged in context.

## Data provenance and rules

`data/source-list.json` holds the German title and source URL for every method,
scraped from the public sidebar index at <https://stuff.twoday.net/>. **Those
two fields are the only archive-derived data.** English working titles, aliases,
risk tier, risk reason, setting, difficulty and the one-line bilingual summaries
are generated in `scripts/gen_data.py`, not taken from the archive. The
summaries in particular are templates filled with the scraped title; many
archive entries are photo-only and contain no method description at all.

Because it is our own microcopy, every teaser is labelled
**„Unsere Kurzfassung / Our summary\"** with a direct *Original ↗* link, on both
method pages and the surprise card. Nothing is presented as a quote from the
archive, and the archive text is never reproduced.

Risk rules (`scripts/gen_data.py`): only genuinely hazardous cases — open
flame, hot appliances, shards, needles, long blades, heavy machinery, animals
or body contact — are `danger` (`Nur fürs Archiv / Archive-only`). Sharp but
hand-edged tools, electricity, ladders and awkward leverage are `caution`
(`Fummelig / Fiddly`); everything else is `low` (`Machbar / Doable`).
Short, ambiguous words are matched as whole words, so `Kühlschrank`,
`Kaffeekanne`, `Holzauto` and the computer `Maus` are no longer flagged. Names
alone do not decide a hazard: `feuerzeug` was removed from the flame keywords
because the archive uses a lighter as a lever, and method 033 is explicitly
overridden to `caution` with `Hebelkante am Flaschenhals — das Feuerzeug kann
abrutschen` / `Lever edge on the bottle neck — the lighter can slip`.
Every non-doable card stores `riskReasonDe` / `riskReasonEn` for the tooltip.
The persistent line is deliberately brief:

> Nur für Volljährige. Augenzwinkern, kein Ratgeber. / Adults only. A wink,
> not a manual.

## Accessibility and SEO

- semantic HTML, 44px minimum tap targets, focus-visible outlines
- the first 50 index rows and all 1,001 method pages work without JavaScript
- JSON-LD: `WebApplication` on the home page, `Article` on method pages
- unique crawlable URLs (`/methode/033-feuerzeug/`), `sitemap.xml`, `llms.txt`
