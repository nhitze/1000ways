#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Classify archive entries by how much story text they contain.

Read-only, deliberately gentle pass over data/source-list.json. Results are
cached incrementally in data/source-classification.json, so an interrupted run
can resume without re-fetching what it already has.

Kinds:
  photo    almost no body text, at least one image
  caption  short quip/intro plus images, no method description
  prose    substantial body text
  text     body text but no images
  error    fetch/parse failed (retried on the next run)
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(ROOT, "data", "source-classification.json")
USER_AGENT = "1000ways-source-classifier/1.0 (static archive guide)"
DELAY = 0.5           # seconds between requests
MAX_CONSECUTIVE_ERRORS = 5

BODY_RE = re.compile(
    r'<div class="storyBody">(.*?)</div>\s*<div class="storyDate">', re.S | re.I
)
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def classify(entry):
    url = entry["sourceUrl"]
    result = {
        "number": entry["number"],
        "titleDe": entry["titleDe"],
        "sourceUrl": url,
        "kind": "error",
        "textChars": 0,
        "wordCount": 0,
        "imageCount": 0,
        "text": "",
    }
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=10) as resp:
                page = resp.read().decode("utf-8", "replace")
            m = BODY_RE.search(page)
            if not m:
                result["error"] = "no storyBody"
                return result
            body = m.group(1)
            result["imageCount"] = len(re.findall(r"<img\b", body, re.I))
            text = TAG_RE.sub(" ", body)
            text = html.unescape(text)
            text = WS_RE.sub(" ", text).strip()
            result["text"] = text[:500]
            result["textChars"] = len(text)
            result["wordCount"] = len(text.split())
            if result["textChars"] <= 20 and result["imageCount"]:
                result["kind"] = "photo"
            elif result["textChars"] <= 160 and result["imageCount"]:
                result["kind"] = "caption"
            elif result["textChars"] > 160:
                result["kind"] = "prose"
            else:
                result["kind"] = "text"
            return result
        except Exception as exc:  # noqa: BLE001
            result["error"] = f"{type(exc).__name__}: {exc}"
            if attempt == 0:
                time.sleep(2)
    return result


def load_cache():
    if not os.path.isfile(CACHE):
        return {}
    data = json.load(open(CACHE, encoding="utf-8"))
    return {
        r["number"]: r for r in data.get("entries", []) if r.get("kind") != "error"
    }


def save_cache(results):
    ordered = sorted(results.values(), key=lambda r: r["number"])
    payload = {
        "generatedFrom": "data/source-list.json",
        "count": len(ordered),
        "entries": ordered,
    }
    with open(CACHE, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=0,
        help="only fetch this many not-yet-cached entries (0 = all)",
    )
    args = parser.parse_args()

    entries = json.load(
        open(os.path.join(ROOT, "data", "source-list.json"), encoding="utf-8")
    )
    results = load_cache()
    todo = [e for e in entries if e["number"] not in results]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(results)} cached, {len(todo)} to fetch", flush=True)

    consecutive_errors = 0
    for i, entry in enumerate(todo, 1):
        result = classify(entry)
        if result["kind"] == "error":
            consecutive_errors += 1
        else:
            consecutive_errors = 0
            results[result["number"]] = result
        if i % 25 == 0 or i == len(todo):
            save_cache(results)
            print(f"  {i}/{len(todo)} done", flush=True)
        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
            save_cache(results)
            print(
                f"stopped after {consecutive_errors} consecutive errors; "
                f"cached {len(results)} entries. Retry later.",
                file=sys.stderr,
                flush=True,
            )
            return 1
        time.sleep(DELAY)

    save_cache(results)
    from collections import Counter
    counts = Counter(r["kind"] for r in results.values())
    print(f"wrote {CACHE} with {len(results)} entries")
    for kind, n in sorted(counts.items()):
        print(f"  {kind:8} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
