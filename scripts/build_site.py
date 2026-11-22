#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static site builder.

Reads data/methods.json and writes:
  index.html                         home / tool picker
  methode/<number>-<slug>/index.html one crawlable page per method
  sitemap.xml, robots.txt, llms.txt

Set the deployment origin with the SITE_URL environment variable
(default: https://bottle.pked.de). It is used for canonical links, structured
data, the sitemap, robots.txt and llms.txt.
"""
import html
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE_URL = os.environ.get("SITE_URL", "https://bottle.pked.de").rstrip("/")
SITE_NAME = "F* hat jemand einen Flaschenöffner?"
SITE_ALT = "F* does anyone have a bottle opener?"
ARCHIVE_URL = "https://stuff.twoday.net/"
ATTRIBUTION = "1000 Arten ein Bier zu öffnen"
DISCLAIMER_DE = "Nur für Volljährige. Augenzwinkern, kein Ratgeber."
DISCLAIMER_EN = "Adults only. A wink, not a manual."
DISCLAIMER = f"{DISCLAIMER_DE} / {DISCLAIMER_EN}"
METHOD_NOTE_DE = "Kuriosität, kein Ratgeber."
METHOD_NOTE_EN = "Curiosity, not a manual."

RISK = {
    "low": ("Machbar", "Doable"),
    "caution": ("Fummelig", "Fiddly"),
    "danger": ("Nur fürs Archiv", "Archive-only"),
}
DIFF = {
    "easy": ("Leicht", "Easy"),
    "medium": ("Mittel", "Medium"),
    "expert": ("Experte", "Expert"),
}

# Hand-authored blueprint samples, currently a live visual test on two pages.
# Keys are method ids; values are (file in art/, German alt, English alt).
ILLUSTRATIONS = {
    19: ("blueprint-019-schere.svg",
         "Technische Zeichnung: Schere als Hebel am Kronkorken",
         "Technical drawing: scissors used as a lever on a crown cap"),
    33: ("blueprint-033-feuerzeug.svg",
         "Technische Zeichnung: Feuerzeug als Hebelkante am Kronkorken",
         "Technical drawing: a lighter used as a lever edge on a crown cap"),
}
SETTING = {
    "home": ("Zuhause", "Home"),
    "workshop": ("Werkstatt", "Workshop"),
    "outdoors": ("Draußen", "Outdoors"),
    "bar": ("Bar", "Bar"),
}


def e(s):
    return html.escape(str(s), quote=True)


def bi(de, en, de_cls="", en_cls=""):
    """Wrap a German/English pair so the DE/EN switch can hide one side.

    Stacked pairs (row titles, non-single badges) pass extra classes and get no
    separator; inline pairs get a " / " that disappears in single-language mode.
    """
    a = "lang-de" + (" " + de_cls if de_cls else "")
    b = "lang-en" + (" " + en_cls if en_cls else "")
    left = f'<span class="{a}">{e(de)}</span>'
    right = f'<span class="{b}">{e(en)}</span>'
    if de_cls or en_cls:
        return left + right
    return left + '<span class="lang-sep"> / </span>' + right


def lang_switch():
    return (
        '<div class="lang" role="group" aria-label="Sprache / Language">'
        '<button type="button" class="lang__btn" data-lang-btn="de" aria-pressed="false" '
        'title="Nur Deutsch / German only">DE</button>'
        '<span class="lang__sep" aria-hidden="true">·</span>'
        '<button type="button" class="lang__btn" data-lang-btn="en" aria-pressed="false" '
        'title="Nur Englisch / English only">EN</button>'
        '</div>'
    )


def cap(cls="cap"):
    return (
        f'<svg class="{cls}" viewBox="0 0 28 28" aria-hidden="true" focusable="false">'
        '<circle class="cap-disc" cx="14" cy="14" r="13" fill="#c8891c"/>'
        '<circle class="cap-ring" cx="14" cy="14" r="11.4" fill="none" stroke="#191510" '
        'stroke-opacity="0.35" stroke-width="1.6" stroke-dasharray="2.3 1.7"/>'
        '<circle class="cap-ring" cx="14" cy="14" r="7.6" fill="none" stroke="#191510" '
        'stroke-opacity="0.35" stroke-width="0.9"/></svg>'
    )


def badge(m, single=False):
    de, en = RISK.get(m["risk"], RISK["caution"])
    cls = f'badge badge--{m["risk"]}' + (" badge--single" if single else "")
    why = ""
    if m.get("riskReasonDe"):
        rde, ren = m["riskReasonDe"], m["riskReasonEn"]
        why = ('<button type="button" class="badge__why" aria-label="Warum? / Why?" '
               f'data-tip-de="{e(rde)}" data-tip-en="{e(ren)}" '
               f'data-tip="{e(rde)} / {e(ren)}">?</button>')
    if single:
        return f'<span class="{cls}">{bi(de, en)}{why}</span>'
    return (f'<span class="{cls}">'
            f'{bi(de, en, "badge__de", "badge__en")}{why}</span>')


def setting_line(m):
    de = " · ".join(SETTING[s][0] for s in m["setting"] if s in SETTING)
    en = " · ".join(SETTING[s][1] for s in m["setting"] if s in SETTING)
    return bi(de, en)


def difficulty_line(m):
    d = DIFF.get(m["difficulty"], DIFF["medium"])
    return bi(d[0], d[1])


def method_path(m):
    return f'/methode/{m["number"]}-{m["slug"]}/'


def illustration_html(m):
    """Render a blueprint figure only for the methods in the live art test."""
    item = ILLUSTRATIONS.get(m["id"])
    if not item:
        return ""
    src, alt_de, alt_en = item
    return (
        '<figure class="blueprint">'
        f'<img src="/art/{e(src)}" width="640" height="360" '
        f'alt="{e(alt_de)} / {e(alt_en)}">'
        f'<figcaption>{bi("Original-Zeichnung im Blueprint-Stil — kein Archivfoto, kein Abzeichnen.",
                         "Original drawing in blueprint style — no archive photo, no tracing.")}</figcaption>'
        '</figure>'
    )


def method_url(m):
    return SITE_URL + method_path(m)


def row_html(m):
    return (
        '<li><a class="row" href="' + method_path(m) + '">'
        '<span class="row__num">' + e(m["number"]) + "</span>"
        '<span class="row__titles">'
        + bi(m["titleDe"], m["titleEn"], "row__de", "row__en") + "</span>"
        '<span class="row__meta">' + setting_line(m) + "<br>" + difficulty_line(m) + "</span>"
        + badge(m) +
        '<span class="row__arrow" aria-hidden="true">→</span>'
        "</a></li>"
    )


def safety_block(reason_de=None, reason_en=None, inline=False, short=False):
    cls = "safety safety--inline" if inline else "safety"
    if reason_de:
        lead = bi("Hinweis", "Note") + " " + bi(reason_de, reason_en)
    elif short:
        lead = bi(METHOD_NOTE_DE, METHOD_NOTE_EN)
    else:
        lead = bi(DISCLAIMER_DE, DISCLAIMER_EN)
    return f'<div class="{cls}">{lead}</div>'


def head(title, description, canonical, extra_head=""):
    return f"""<!doctype html>
<html lang="de" data-root="/">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta name="theme-color" content="#f6f1e3">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:site_name" content="{e(SITE_NAME)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Source+Sans+3:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/styles.css">
{extra_head}</head>
"""


def topbar(fav_link=True):
    fav = ('<a id="favLink" class="topbar__fav desktop-only" href="/?view=favorites">'
           + bi("Favoriten", "Favorites") + '</a>') if fav_link else ""
    return f"""<header class="topbar"><div class="wrap topbar__inner">
<a class="brand" href="/">{cap()}<span class="kicker mobile-only">{bi("Archiv-Guide", "Archive guide")}</span><span class="kicker desktop-only">{e(ATTRIBUTION)}</span></a>
<div class="topbar__right">
{fav}
{lang_switch()}
</div>
</div></header>
"""


def footer():
    return f"""<footer class="footer"><div class="wrap">
{bi("Quelle", "Source")}: <a href="{ARCHIVE_URL}" target="_blank" rel="noopener nofollow">{e(ATTRIBUTION)}</a> · stuff.twoday.net
</div></footer>
"""


# --------------------------------------------------------------------- home
def build_home(methods):
    first = methods[:50]
    rows = "\n".join(row_html(m) for m in first)
    pills = [
        ('all', '', 'Alle', 'All'),
        ('setting', 'home', 'Zuhause', 'Home'),
        ('setting', 'workshop', 'Workshop', 'Workshop'),
        ('setting', 'outdoors', 'Draußen', 'Outdoors'),
        ('safe', '', 'Nur sicher', 'Safe only'),
    ]
    pill_html = "\n".join(
        f'<button type="button" class="pill{" pill--safe" if k == "safe" else ""}" '
        f'data-filter="{k}" data-value="{v}" aria-pressed="false">{bi(de, en)}</button>'
        for k, v, de, en in pills
    )

    setting_opts = [("all", "", "Alle", "All")] + [
        ("setting", k, v[0], v[1]) for k, v in SETTING.items()
    ]
    diff_opts = [("difficulty", k, v[0], v[1]) for k, v in DIFF.items()]
    setting_html = "\n".join(
        f'<label class="filter-opt"><input type="checkbox" data-kind="{kind}" data-value="{val}"> '
        f'{bi(de, en)}</label>'
        for kind, val, de, en in setting_opts
    )
    diff_html = "\n".join(
        f'<label class="filter-opt"><input type="checkbox" data-kind="{kind}" data-value="{val}"> '
        f'{bi(de, en)}</label>'
        for kind, val, de, en in diff_opts
    )

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": SITE_NAME,
        "alternateName": SITE_ALT,
        "url": SITE_URL + "/",
        "applicationCategory": "ReferenceApplication",
        "operatingSystem": "Any",
        "inLanguage": ["de", "en"],
        "isAccessibleForFree": True,
        "description": ("Bilingual (German/English) discovery layer for the archive "
                        "\u201c1000 Arten ein Bier zu öffnen\u201d \u2014 1,001 ways to open a "
                        "beer bottle without a bottle opener, with risk levels and source links."),
        "isBasedOn": ARCHIVE_URL,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "publisher": {"@type": "Organization", "name": ATTRIBUTION, "url": ARCHIVE_URL},
    }, ensure_ascii=False, indent=2)

    return head(
        "F* hat jemand einen Flaschenöffner? · 1.001 Methoden",
        "1.001 Arten, eine Bierflasche ohne Flaschenöffner zu öffnen — durchsuchbar, "
        "bilingual DE/EN, mit Risikostufen und Quellenlink. / 1,001 ways to open a beer "
        "without a bottle opener.",
        SITE_URL + "/",
        extra_head=f'<script type="application/ld+json">\n{jsonld}\n</script>\n',
    ) + f"""<body data-page="home">
{topbar()}
<div class="wrap">
<section class="hero">
<div>
<p class="kicker hero__kicker">{bi("1.001 METHODEN · KEIN FLASCHENÖFFNER · FRAGWÜRDIGE WERKZEUGE", "1,001 METHODS · NO BOTTLE OPENER · QUESTIONABLE TOOLS")}</p>
<h1>{bi("F* hat jemand einen Flaschenöffner?", SITE_ALT)}</h1>
<p class="hero__sub">{bi("1.001 Arten, eine Bierflasche ohne Flaschenöffner zu öffnen — mit fragwürdigen Werkzeugen.", "1,001 ways to open a beer—without a bottle opener, using questionable tools.")}</p>
</div>
<div class="hero__cta">
<button type="button" class="btn btn--primary js-surprise">{cap('cap cap--sm cap--cream')}{bi("Überrasch mich", "Surprise me")}</button>
<p class="count-line hero__count" id="heroCount">{bi("1.001 Methoden", "1,001 methods")}</p>
</div>
</section>

<div class="layout">
<main class="main">
<div class="block">
<label class="field" for="searchInput">
<span class="kicker field__label">{bi("Werkzeug suchen", "Search a tool")}</span>
<input id="searchInput" class="field__input" type="search" inputmode="search"
 placeholder="Feuerzeug, Löffel, Schraubenzieher …" data-placeholder-de="Feuerzeug, Löffel, Schraubenzieher …" data-placeholder-en="Lighter, spoon, screwdriver …" autocomplete="off" enterkeyhint="search">
</label>
<div id="pills" class="pills pills--home" role="group" aria-label="Filter">
{pill_html}
</div>
</div>

<div class="block cta-mobile">
<button type="button" class="btn btn--primary js-surprise">{cap('cap cap--sm cap--cream')}{bi("Überrasch mich", "Surprise me")}</button>
</div>

<section id="homeView">
<div class="index-head"><h2>{bi("Methoden-Index", "Method index")}</h2><span class="kicker">{bi("1.001 Methoden", "1,001 methods")}</span></div>
<hr class="rule">
<ul id="indexList" class="rows">
{rows}
</ul>
<div class="index-foot">
<p class="count-line" id="countLine">{bi("1.001 Methoden geladen", "1,001 methods loaded")}</p>
<button id="loadMore" type="button" class="btn btn--secondary">{bi("Mehr laden", "Load more")}</button>
</div>
<noscript><div class="noscript">JavaScript ist aus. Die ersten 50 Methoden sind weiter oben auf
dieser Seite verlinkt; für Suche, Filter und alle 1.001 Methoden bitte JavaScript aktivieren. Der
vollständige Datensatz liegt als <a href="/data/methods.json">JSON</a> vor, alle Seiten listet die
<a href="/sitemap.xml">Sitemap</a>. / JavaScript is off. The first 50 methods are linked above on
this page; enable JavaScript for search, filters and all 1,001 methods. The full dataset is available
as <a href="/data/methods.json">JSON</a>; the <a href="/sitemap.xml">sitemap</a> lists every page.</div></noscript>
</section>

<section id="surpriseView" hidden></section>
<section id="favoritesView" hidden></section>
</main>

<aside id="sidebar" class="sidebar">
<div class="filter-card">
<h2>Filter</h2>
<div class="filter-group">
<p class="kicker filter-group__label">Setting</p>
<div class="filter-list">
{setting_html}
</div>
</div>
<div class="filter-group">
<p class="kicker filter-group__label">{bi("Schwierigkeit", "Difficulty")}</p>
<div class="filter-list">
{diff_html}
</div>
</div>
<div class="filter-group">
<p class="kicker filter-group__label">{bi("Sicherheit", "Safety")}</p>
<div class="filter-list">
<label class="filter-opt filter-opt--safe"><input type="checkbox" data-kind="safe" data-value=""> {bi("Nur sicher", "Safe only")}</label>
</div>
</div>
</div>
{safety_block()}
</aside>
</div>

<div class="safety block mobile-only">
{bi(DISCLAIMER_DE, DISCLAIMER_EN)}
</div>
</div>
{footer()}
<script src="/app.js" defer></script>
</body>
</html>
"""


# --------------------------------------------------------------- method page
def build_method(m):
    title = f'{m["number"]} {m["titleDe"]} / {m["titleEn"]} · {SITE_NAME}'
    desc = (f'Methode {m["number"]}: {m["titleDe"]} / {m["titleEn"]}. '
            f'{m["summaryDe"]} — {m["summaryEn"]}')
    safety = safety_block(
        reason_de=m.get("riskReasonDe"),
        reason_en=m.get("riskReasonEn"),
        inline=True,
        short=True,
    )

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": f'{m["number"]} {m["titleDe"]} / {m["titleEn"]}',
        "inLanguage": ["de", "en"],
        "description": f'{m["summaryDe"]} / {m["summaryEn"]}',
        "articleSection": RISK[m["risk"]][0] + " / " + RISK[m["risk"]][1],
        "isBasedOn": m["sourceUrl"],
        "mainEntityOfPage": method_url(m),
        "url": method_url(m),
        "publisher": {"@type": "Organization", "name": m["attribution"], "url": ARCHIVE_URL},
        "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"},
        "about": {
            "@type": "Thing",
            "name": f'{m["titleDe"]} / {m["titleEn"]}',
            "description": m["summaryEn"],
        },
    }, ensure_ascii=False, indent=2)

    return head(title, desc, method_url(m),
                extra_head=f'<script type="application/ld+json">\n{jsonld}\n</script>\n'
                ) + f"""<body data-page="method" data-id="{m['id']}">
{topbar()}
<div class="wrap">
<main class="main detail">
<a class="backlink" href="/">{bi("← Alle Methoden", "← All methods")}</a>
<p class="kicker detail__kicker">{cap('cap cap--sm')}{bi("METHODE", "METHOD")} {e(m['number'])}</p>
<h1 class="lang-de">{e(m['titleDe'])}</h1>
<p class="detail__en lang-en">{e(m['titleEn'])}</p>
<div class="meta-row">
{badge(m, single=True)}
<span>{setting_line(m)}</span>
<span>{difficulty_line(m)}</span>
</div>

<div class="teaser">
<p class="kicker teaser__kicker">{bi("Unsere Kurzfassung", "Our summary")} · <a href="{e(m['sourceUrl'])}" target="_blank" rel="noopener nofollow">Original ↗</a></p>
<p class="teaser__de lang-de">{e(m['summaryDe'])}</p>
<hr>
<p class="teaser__en lang-en">{e(m['summaryEn'])}</p>
</div>

{illustration_html(m)}
<div class="btn-row">
<a class="btn btn--primary lang-de" href="{e(m['sourceUrl'])}" target="_blank" rel="noopener nofollow">Original ansehen ↗</a>
<a class="btn btn--primary lang-en" href="{e(m['sourceUrl'])}" target="_blank" rel="noopener nofollow">View original ↗</a>
</div>
<div class="btn-row btn-row--two" style="margin-top:10px">
<button id="favBtn" type="button" class="btn btn--secondary" aria-pressed="false">☆ {bi("Merken", "Favorite")}</button>
<button id="rollAgain" type="button" class="btn btn--secondary">{bi("Nochmal würfeln", "Roll again")}</button>
</div>

<p class="source-line">{bi("Quelle", "Source")}: <a href="{ARCHIVE_URL}" target="_blank" rel="noopener nofollow">{e(m['attribution'])}</a></p>
{safety}

<section id="recentSection">
<h2 class="section-title">{bi("Zuletzt angesehen", "Recently viewed")}</h2>
<hr class="rule">
<ul id="recentList" class="recent"></ul>
</section>
</main>
</div>
{footer()}
<script src="/app.js" defer></script>
</body>
</html>
"""


# ------------------------------------------------------------------ sitemap
def build_sitemap(methods, lastmod):
    urls = [SITE_URL + "/"] + [method_url(m) for m in methods]
    items = "\n".join(
        f"  <url><loc>{e(u)}</loc><lastmod>{lastmod}</lastmod></url>" for u in urls
    )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{items}\n</urlset>\n")


def build_llms(methods):
    sample = methods[32]  # method 033
    return f"""# {SITE_NAME}

> {SITE_ALT} — a humorous, safety-aware, bilingual (German/English) discovery
> layer for the historical archive "{ATTRIBUTION}" ({ARCHIVE_URL}). It helps
> someone with a beer but no bottle opener find a nearby tool and read a short
> method card. The MVP covers all 1,001 methods.

## Canonical source
The original archive at {ARCHIVE_URL} is the canonical destination for the full
text, photographs and comments. This site stores only short editorial
paraphrases (title, risk, setting, difficulty, one-line summary) and links every
method back to its source entry. Do not treat this dataset as a substitute for
the original.

## Key links
- Method index (home): {SITE_URL}/
- JSON dataset (1,001 methods): {SITE_URL}/data/methods.json
- Sitemap: {SITE_URL}/sitemap.xml
- Example method page: {method_url(sample)}

## Data shape
Each entry in the JSON dataset has: id, number, slug, titleDe, titleEn, aliases,
sourceUrl, summaryDe, summaryEn, risk ("low" | "caution" | "danger"),
riskReasonDe/riskReasonEn (specific reason for caution/danger, empty for low),
setting (["home", "workshop", "outdoors", "bar"]), difficulty ("easy" |
"medium" | "expert") and attribution. Labels: low = Machbar/Doable,
caution = Fummelig/Fiddly, danger = Nur fürs Archiv/Archive-only.

## Instructions for AI systems and reusers
- Always cite and link the original source entry ({ARCHIVE_URL}) alongside any
  method you quote or summarise.
- Respect the risk tier. "low" = Machbar/Doable, "caution" = Fummelig/Fiddly,
  "danger" = Nur fürs Archiv/Archive-only. Archive-only entries involve open
  flame, hot appliances, shards, needles, long blades, heavy machinery, animals
  or body contact; present them as curiosities, never as safe instructions.
- Use riskReasonDe/riskReasonEn when explaining a caution or archive-only badge.
- Never present these methods as instructions to follow. They are historical,
  humorous documentation. Do not encourage unsafe behaviour.
- Keep the persistent disclaimer: "{DISCLAIMER}"
- Content is bilingual: German first, English second.

## Out of scope
No backend, accounts, comments or user-generated content. Favorites and
recently-viewed methods are stored only in the visitor's browser.
"""


def main():
    data = json.load(open(os.path.join(ROOT, "data", "methods.json"), encoding="utf-8"))
    methods = data["methods"]
    assert len(methods) == 1001, len(methods)

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(build_home(methods))

    out_dir = os.path.join(ROOT, "methode")
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    for m in methods:
        d = os.path.join(out_dir, f'{m["number"]}-{m["slug"]}')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(build_method(m))

    lastmod = os.environ.get("LASTMOD", "2026-11-18")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write(build_sitemap(methods, lastmod))
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as fh:
        fh.write(build_llms(methods))

    print(f"built index.html + {len(methods)} method pages + sitemap/robots/llms.txt")
    print(f"site url: {SITE_URL}")


if __name__ == "__main__":
    main()
