#!/usr/bin/env python3
"""
Rewrites each calculator's on-page category signals to match calculators.json:
  - the .calc-tag chip (emoji + category name)
  - the breadcrumb category link (href + text)
  - the JSON-LD BreadcrumbList position-2 (name + item URL)
Run after editing calculators.json:  python3 scripts/sync_calc_tags.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, "calculators.json"), encoding="utf-8"))
DOMAIN = M["domain"]
CATBY = {c["slug"]: c for c in M["categories"]}

changed = []
for c in M["calculators"]:
    if c["status"] != "live":
        continue
    path = os.path.join(ROOT, "calculators", c["file"])
    if not os.path.exists(path):
        print("!! missing", c["file"]); continue
    cat = CATBY[c["category"]]
    slug, emoji = cat["slug"], cat["emoji"]
    name_html = cat["name"].replace("&", "&amp;")
    name_json = cat["name"]
    s = open(path, encoding="utf-8").read(); o = s

    # 1) calc-tag
    s = re.sub(r'(<div class="calc-tag">)([^<]*)(</div>)',
               lambda m: m.group(1) + emoji + " " + name_html + m.group(3), s, count=1)

    # 2) breadcrumb category link (href + text) — the <a> after the first bc-sep
    s = re.sub(r'(<nav class="breadcrumb".*?<span class="bc-sep">›</span>\s*<a href=")[^"]*(">)[^<]*(</a>)',
               lambda m: m.group(1) + "../categories/" + slug + ".html" + m.group(2) + name_html + m.group(3),
               s, count=1, flags=re.S)

    # 3) JSON-LD breadcrumb position 2 (name + item)
    s = re.sub(r'("position": 2, "name": ")[^"]*(", "item": "' + re.escape(DOMAIN) + r'/categories/)[^"]*(\.html")',
               lambda m: m.group(1) + name_json + m.group(2) + slug + m.group(3), s, count=1)

    if s != o:
        open(path, "w", encoding="utf-8").write(s); changed.append(c["file"])

print(f"Synced tags/breadcrumbs in {len(changed)} calculator file(s):")
for f in sorted(changed): print("  ", f)
