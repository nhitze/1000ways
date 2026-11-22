#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dependency-free sanity checks for the built site."""
import glob
import json
import os
import re
import sys
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = os.environ.get("SITE_URL", "https://bottle.pked.de").rstrip("/")
errors = []


def fail(msg):
    errors.append(msg)


data = json.load(open(os.path.join(ROOT, "data", "methods.json"), encoding="utf-8"))
methods = data["methods"]
if len(methods) != 1001:
    fail(f"expected 1001 methods, found {len(methods)}")

by_id = {m["id"]: m for m in methods}
ids = [m["id"] for m in methods]
if sorted(ids) != list(range(1, 1002)):
    fail("method ids are not exactly 1..1001")

# every method has the required fields
for m in methods:
    for k in ("id", "number", "slug", "titleDe", "titleEn", "aliases", "sourceUrl",
              "summaryDe", "summaryEn", "risk", "riskReasonDe", "riskReasonEn",
              "setting", "difficulty", "attribution"):
        if k not in m:
            fail(f"method {m.get('id')} missing field {k}")
    if m["risk"] not in ("low", "caution", "danger"):
        fail(f"method {m['id']} bad risk {m['risk']}")
    if m["risk"] == "low" and (m["riskReasonDe"] or m["riskReasonEn"]):
        fail(f"method {m['id']} low risk has a reason")
    if m["risk"] != "low" and not (m["riskReasonDe"] and m["riskReasonEn"]):
        fail(f"method {m['id']} missing a risk reason")
    if m["difficulty"] not in ("easy", "medium", "expert"):
        fail(f"method {m['id']} bad difficulty {m['difficulty']}")
    if not m["setting"] or any(s not in ("home", "workshop", "outdoors", "bar") for s in m["setting"]):
        fail(f"method {m['id']} bad setting {m['setting']}")
    if not m["sourceUrl"].startswith("https://stuff.twoday.net/stories/"):
        fail(f"method {m['id']} source not on the archive: {m['sourceUrl']}")
    if m["attribution"] != "1000 Arten ein Bier zu öffnen":
        fail(f"method {m['id']} wrong attribution")
    if f"{m['titleDe']} kann " in m["summaryDe"]:
        fail(f"method {m['id']} has a title-as-subject agreement bug")

# content safety: danger methods must not appear in the safe-only pool
danger = [m for m in methods if m["risk"] == "danger"]
safe = [m for m in methods if m["risk"] != "danger"]
if not danger:
    fail("no danger methods detected")
if len(danger) + len(safe) != 1001:
    fail("risk partition does not add up")

# home page
home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
required = [
    # German half
    "1.001 METHODEN · KEIN FLASCHENÖFFNER · FRAGWÜRDIGE WERKZEUGE",
    "F* hat jemand einen Flaschenöffner?",
    "Werkzeug suchen",
    "Feuerzeug, Löffel, Schraubenzieher",
    "Überrasch mich",
    "Mehr laden",
    "1.001 Methoden geladen",
    "Nur für Volljährige",
    "Augenzwinkern, kein Ratgeber",
    "Machbar",
    "Methoden-Index",
    # English half
    "1,001 METHODS · NO BOTTLE OPENER · QUESTIONABLE TOOLS",
    "F* does anyone have a bottle opener?",
    "Search a tool",
    "Lighter, spoon, screwdriver",
    "Surprise me",
    "Load more",
    "1,001 methods loaded",
    "Adults only",
    "A wink, not a manual",
    "Doable",
    "Method index",
    # switch + tooltip
    "data-lang-btn=\"de\"",
    "data-lang-btn=\"en\"",
    "lang-sep",
    "data-placeholder-de",
    "data-placeholder-en",
    "badge__why",
    "data-tip-de=",
    "data-tip-en=",
]
for s in required:
    if s not in home:
        fail(f"home page missing copy: {s!r}")
if f'rel="canonical" href="{SITE_URL}/"' not in home:
    fail("home canonical does not use the live origin")
if "application/ld+json" not in home or '"@type": "WebApplication"' not in home:
    fail("home page missing WebApplication JSON-LD")
if len(re.findall(r'<li><a class="row"', home)) != 50:
    fail("home page should server-render exactly 50 index rows")

app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
if "Unsere Kurzfassung" not in app_js or "Our summary" not in app_js:
    fail("app.js result card does not label the summary as ours")

# blueprint art: a live visual test on exactly two method pages
blueprints = {
    19: "blueprint-019-schere.svg",
    33: "blueprint-033-feuerzeug.svg",
}
for mid, filename in blueprints.items():
    if not os.path.isfile(os.path.join(ROOT, "art", filename)):
        fail(f"missing blueprint art file art/{filename}")

# method pages
pages = glob.glob(os.path.join(ROOT, "methode", "*", "index.html"))
if len(pages) != 1001:
    fail(f"expected 1001 method pages, found {len(pages)}")
blueprint_count = 0
for p in pages:
    t = open(p, encoding="utf-8").read()
    m = re.search(r'data-id="(\d+)"', t)
    if not m:
        fail(f"no data-id in {p}")
        continue
    n = int(m.group(1))
    method = by_id[n]
    if method["sourceUrl"] not in t:
        fail(f"method page {n} missing its source link")
    if 'rel="canonical"' not in t or '"@type": "Article"' not in t:
        fail(f"method page {n} missing canonical/JSON-LD")
    if "Quelle</span>" not in t or "Source</span>:" not in t:
        fail(f"method page {n} missing bilingual source line")
    if f'rel="canonical" href="{SITE_URL}/methode/' not in t:
        fail(f"method page {n} canonical does not use the live origin")
    if 'data-lang-btn="de"' not in t or 'data-lang-btn="en"' not in t:
        fail(f"method page {n} missing the language switch")
    if "Unsere Kurzfassung" not in t or "Our summary" not in t:
        fail(f"method page {n} does not label the summary as ours")
    if "Kurz gesagt" in t:
        fail(f"method page {n} still presents the summary as archive copy")
    if n == 33 and ("Hebelkante am Flaschenhals" not in t
                    or "Flamme &amp; Hitze" in t):
        fail("method 33 still uses the false flame reason")
    figs = re.findall(r'<figure class="blueprint">.*?</figure>', t, re.S)
    if n == 33 and figs and ("Flamme" in figs[0] or "flame" in figs[0]):
        fail("method 33 blueprint still depicts a flame")
    blueprint_count += len(figs)
    if n in blueprints:
        if len(figs) != 1 or f'/art/{blueprints[n]}' not in figs[0]:
            fail(f"method page {n} missing its blueprint figure")
        elif ("Original-Zeichnung im Blueprint-Stil" not in figs[0]
              or "Original drawing in blueprint style" not in figs[0]):
            fail(f"method page {n} blueprint caption is not bilingual")
    elif figs:
        fail(f"method page {n} unexpectedly has blueprint art")
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            json.loads(block)
        except Exception as exc:  # noqa: BLE001
            fail(f"invalid JSON-LD on method {n}: {exc}")
if blueprint_count != len(blueprints):
    fail(f"expected {len(blueprints)} blueprint figures, found {blueprint_count}")

# sitemap
sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
try:
    xml.dom.minidom.parseString(sm)
except Exception as exc:  # noqa: BLE001
    fail(f"sitemap is not valid XML: {exc}")
if sm.count("<url>") != 1002:
    fail(f"sitemap should have 1002 urls, has {sm.count('<url>')}")
if f"<loc>{SITE_URL}/</loc>" not in sm:
    fail("sitemap does not use the live origin")

robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
if f"Sitemap: {SITE_URL}/sitemap.xml" not in robots:
    fail("robots.txt does not use the live origin")

# llms.txt
llms = open(os.path.join(ROOT, "llms.txt"), encoding="utf-8").read()
for s in ("methods.json", "sitemap.xml", "stuff.twoday.net", "Archive-only",
          "riskReasonDe", "Augenzwinkern, kein Ratgeber", SITE_URL):
    if s not in llms:
        fail(f"llms.txt missing {s!r}")

if errors:
    print("FAILED:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print(f"OK: 1001 methods, {len(pages)} pages, sitemap with 1002 urls, "
      f"{len(danger)} danger / {len(safe)} safe.")
