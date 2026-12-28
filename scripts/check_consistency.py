#!/usr/bin/env python3
"""
SageMyHealth consistency checker — verifies the live site matches calculators.json.
Run:  python3 scripts/check_consistency.py    (exit 0 = pass, 1 = drift found)
Checks:
  A. Every live calculator file exists on disk.
  B. Each live calculator's on-page calc-tag (emoji + name) matches its canonical category.
  C. Every calculator .html on disk is listed in the manifest (no orphans).
  D. Homepage category cards + counts match the manifest.
  E. Homepage stat numbers (live count, category count) match.
  F. Sitemap lists every live calculator and every category page.
"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, "calculators.json"), encoding="utf-8"))
CATS = M["categories"]; CATBY = {c["slug"]: c for c in CATS}
CALCS = M["calculators"]
LIVE = [c for c in CALCS if c["status"] == "live"]

def cats_of(c): return [c["category"]] + c.get("also_in", [])
def norm(s): return html.unescape(s).replace("&amp;", "&").strip()

problems, notes = [], []

# A + B  files exist, calc-tag matches canonical category
for c in LIVE:
    p = os.path.join(ROOT, "calculators", c["file"])
    if not os.path.exists(p):
        problems.append(f"[A] missing file: calculators/{c['file']}"); continue
    s = open(p, encoding="utf-8").read()
    m = re.search(r'<div class="calc-tag">([^<]*)</div>', s)
    if not m:
        problems.append(f"[B] {c['file']}: no calc-tag found"); continue
    tag = norm(m.group(1))
    cat = CATBY[c["category"]]
    want = f'{cat["emoji"]} {cat["name"]}'
    if tag != want:
        problems.append(f"[B] {c['file']}: calc-tag '{tag}' != manifest '{want}'")

# C  orphan files on disk
disk = {f for f in os.listdir(os.path.join(ROOT, "calculators")) if f.endswith(".html")}
manifest_files = {c["file"] for c in LIVE}
for f in sorted(disk - manifest_files):
    problems.append(f"[C] orphan calculator on disk (not in manifest): calculators/{f}")

# D  homepage grid
idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
mgrid = re.search(r'<div class="category-grid">(.*?)</div>\s*</div>\s*</section>', idx, re.S)
if not mgrid:
    problems.append("[D] could not locate homepage category-grid")
else:
    grid = mgrid.group(1)
    cards = re.findall(r'href="categories/([a-z-]+)\.html".*?cat-info-name">([^<]+)</div><div class="cat-info-count">(\d+) calculator', grid)
    seen = [slug for slug, _, _ in cards]
    for cat in CATS:
        want_n = len(set(c["file"] for c in LIVE if cat["slug"] in cats_of(c)))
        found = [x for x in cards if x[0] == cat["slug"]]
        if not found:
            problems.append(f"[D] homepage missing card for '{cat['slug']}'")
        elif int(found[0][2]) != want_n:
            problems.append(f"[D] homepage '{cat['slug']}' count {found[0][2]} != expected {want_n}")
    if len(seen) != len(CATS):
        problems.append(f"[D] homepage has {len(seen)} category cards, manifest has {len(CATS)}")

# E  stat numbers
def stat(label):
    m = re.search(r'<div class="stat-num">(\d+)</div><div class="stat-label">'+re.escape(label), idx)
    return int(m.group(1)) if m else None
if stat("Free calculators") != len(LIVE):
    problems.append(f"[E] homepage 'Free calculators' = {stat('Free calculators')} != {len(LIVE)}")
if stat("Health categories") != len(CATS):
    problems.append(f"[E] homepage 'Health categories' = {stat('Health categories')} != {len(CATS)}")

# F  sitemap coverage
sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
for c in LIVE:
    if f'calculators/{c["file"]}' not in sm: problems.append(f"[F] sitemap missing calculators/{c['file']}")
for cat in CATS:
    if f'categories/{cat["slug"]}.html' not in sm: problems.append(f"[F] sitemap missing categories/{cat['slug']}.html")

# report
print(f"SageMyHealth consistency check — {len(LIVE)} live calculators, {len(CATS)} categories\n")
if problems:
    print(f"❌ {len(problems)} issue(s) found:")
    for p in problems: print("   " + p)
    sys.exit(1)
else:
    print("✅ PASS — site matches calculators.json (tags, counts, stats, sitemap all aligned).")
    sys.exit(0)
