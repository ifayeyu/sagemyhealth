#!/usr/bin/env python3
"""
SageMyHealth site generator — SINGLE SOURCE OF TRUTH driven.
Reads ../calculators.json and regenerates:
  1. categories/<slug>.html   (one hub page per category)
  2. index.html               (category grid + the two stat numbers)
  3. sitemap.xml              (category + calculator <url> entries)
Run:  python3 scripts/generate_site.py
"""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = json.load(open(os.path.join(ROOT, "calculators.json"), encoding="utf-8"))
DOMAIN = M["domain"]
CATS = M["categories"]
CATBY = {c["slug"]: c for c in CATS}
CALCS = M["calculators"]
GROUPS = M.get("groups", [])
RETIRED = M.get("retired", {})

# Homepage search terms per calculator (short phrases a user would type).
# Any live calculator missing here still gets a basic key from its title's first word,
# so nothing is ever unsearchable — add entries to improve quality.
SEARCH = {
 "bmi.html":["bmi","body mass"], "healthy-weight.html":["healthy weight","ideal weight"],
 "waist-to-height.html":["waist","waist to height","whtr"],
 "heart-rate.html":["heart rate","target heart","cardio zone"],
 "ascvd-risk.html":["ascvd","heart age","stroke risk","10 year risk"],
 "prevent-risk.html":["prevent","cardiovascular risk","cvd risk","heart disease risk"],
 "blood-pressure.html":["blood pressure","hypertension"],
 "tdee.html":["tdee","calorie","calories","maintenance calorie"],
 "carb-calculator.html":["carb","carbs","carbohydrate"],
 "fat-intake-calculator.html":["fat intake","how much fat","dietary fat","saturated fat"],
 "water-intake.html":["water","hydration"],
 "period-tracker.html":["period","menstrual","cycle"],
 "breast-cancer-risk.html":["breast cancer","gail"],
 "colorectal-cancer-risk.html":["colorectal","colon cancer","bowel cancer","colonoscopy"],
 "lung-cancer-risk.html":["lung cancer","smoking","pack year"],
 "anxiety-score.html":["anxiety","gad","panic"],
 "adhd-burnout.html":["adhd burnout","autistic burnout","masking"],
 "executive-function.html":["executive function","executive dysfunction"],
 "adhd-nutrition.html":["adhd nutrition","adhd diet"], "burnout-risk.html":["burnout"],
 "iron-deficiency.html":["iron","ferritin","low iron"], "anemia-screener.html":["anemia","anaemia"],
 "menstrual-iron.html":["menstrual iron","period iron","heavy period"],
 "thyroid-fatigue.html":["thyroid","hypothyroid"],
 "blood-glucose.html":["blood glucose","glucose","blood sugar"],
 "insulin-resistance.html":["insulin resistance"],
 "insulin-sensitivity.html":["homa","insulin sensitivity","fasting insulin"],
 "prediabetes-risk.html":["prediabetes","pre-diabetes","diabetes risk"],
 "metabolic-syndrome.html":["metabolic syndrome"],
 "lung-capacity.html":["lung capacity","breathing","lung function","respiratory"],
 "calories-burned.html":["calories burned","exercise calorie","burn calorie"],
 "energy-deficit-calculator.html":["energy deficit","energy availability","red-s","reds","underfueling","under fuelling"],
 "due-date.html":["due date","how many weeks pregnant"],
 "conception-window.html":["ovulation","fertile window","conception","fertility"],
 "brain-age.html":["brain age"], "brain-fatigue.html":["brain fatigue","mental fatigue","brain fog"],
 "cognitive-health.html":["cognitive health","memory test","mental clarity","focus test"],
 "brain-nutrition-score.html":["brain nutrition","brain food","mind diet"],
 "hair-loss-risk.html":["hair loss","balding","hair thinning"],
 "female-hair-loss-screener.html":["female hair loss","women hair loss"],
 "hair-nutrition-deficiency.html":["hair nutrition","hair vitamin","biotin"],
 "postpartum-hair-loss.html":["postpartum hair","hair after birth"],
 "sleep-need.html":["sleep need","how much sleep","sleep","insomnia"],
 "sleep-debt.html":["sleep debt","sleep deprivation","sleep deficit"],
 "sleep-quality.html":["sleep quality","psqi"],
 "biological-age.html":["biological age","bio age","real age","longevity"],
}
# General single-word fallbacks → a representative calculator or category page.
CAT_SEARCH = {
 "cancer":"categories/cancer-risk.html", "brain":"calculators/brain-fatigue.html",
 "hair":"calculators/hair-loss-risk.html", "diabetes":"calculators/blood-glucose.html",
 "heart":"calculators/heart-rate.html", "weight":"calculators/bmi.html",
 "nutrition":"categories/nutrition-diet.html", "fitness":"categories/fitness-exercise.html",
 "pregnancy":"calculators/due-date.html", "adhd":"calculators/adhd-burnout.html",
}

def cats_of(calc):
    """Every category slug a calculator should appear on (canonical + also_in)."""
    return [calc["category"]] + calc.get("also_in", [])

def live_in(slug):
    return [c for c in CALCS if c["status"] == "live" and slug in cats_of(c)]

def soon_in(slug):
    return [c for c in CALCS if c["status"] == "coming-soon" and c["category"] == slug]

# ---------- shared template pieces (must match existing hub-page styling) ----------
CSS = """
*,*::before,*::after{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
body{font-family:'Inter',-apple-system,BlinkMacSystemFont,sans-serif;color:var(--text-dark);background:var(--white);line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}button{cursor:pointer;font-family:inherit}img{display:block;max-width:100%}
:root{--sage:#3B6A3A;--sage-dark:#0A3D2A;--sage-mid:#5C8A5C;--sage-light:#EBF2EC;--sage-pale:#F2F7F3;--cream:#E3FFB3;--white:#fff;--text-dark:#1A2E1E;--text-mid:#4A5568;--text-light:#718096;--border:#E2EBE4;--border-mid:#C8D9CC;--shadow-xs:0 1px 2px rgba(59,106,58,.06);--shadow-sm:0 1px 6px rgba(59,106,58,.08);--shadow-md:0 4px 16px rgba(59,106,58,.12);--shadow-lg:0 8px 32px rgba(59,106,58,.16);--shadow-xl:0 16px 48px rgba(59,106,58,.18);--r-sm:8px;--r:12px;--r-lg:20px;--r-xl:28px}
.site-nav{position:sticky;top:0;z-index:200;background:rgba(255,255,255,.96);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-bottom:1px solid var(--border)}
.nav-inner{max-width:1200px;margin:0 auto;padding:0 24px;height:68px;display:flex;align-items:center;justify-content:space-between;gap:32px}
.nav-logo{display:flex;align-items:center;gap:10px;flex-shrink:0}
.nav-links{display:flex;align-items:center;gap:28px;list-style:none;flex:1;justify-content:center}
.nav-links a{color:var(--text-mid);font-size:15px;font-weight:500;transition:color .2s}
.nav-links a:hover{color:var(--sage)}
.nav-btn{background:var(--sage);color:#fff;border:none;padding:9px 20px;border-radius:var(--r-sm);font-size:14px;font-weight:600;transition:background .2s}
.nav-btn:hover{background:var(--sage-dark)}
.nav-hamburger{display:none;flex-direction:column;justify-content:center;gap:5px;background:none;border:none;padding:8px;border-radius:8px;flex-shrink:0}
.nav-hamburger span{display:block;width:22px;height:2.5px;background:var(--text-dark);border-radius:2px;transition:all .2s}
.mobile-menu{display:none;position:fixed;inset:0;z-index:999}
.mobile-menu.open{display:block}
.mobile-overlay{position:absolute;inset:0;background:rgba(0,0,0,.45);backdrop-filter:blur(2px)}
.mobile-drawer{position:absolute;top:0;right:0;width:min(300px,84vw);height:100%;background:#fff;display:flex;flex-direction:column;box-shadow:-4px 0 40px rgba(0,0,0,.18)}
.mobile-drawer-head{display:flex;align-items:center;justify-content:space-between;padding:18px 20px 14px;border-bottom:1px solid var(--border)}
.mobile-drawer-logo{font-size:15px;font-weight:700}
.mobile-close{background:none;border:none;font-size:20px;padding:4px 8px;color:var(--text-light);border-radius:6px;line-height:1}
.mobile-nav-links{padding:14px 12px;flex:1;display:flex;flex-direction:column;gap:4px}
.mobile-nav-link{display:flex;align-items:center;gap:14px;padding:13px 16px;border-radius:12px;font-size:16px;font-weight:600;color:var(--text-dark)}
.mobile-nav-link:hover{background:var(--sage-light);color:var(--sage)}
.mobile-link-icon{width:40px;height:40px;background:var(--sage-light);border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:18px;flex-shrink:0}
.mobile-browse-btn{display:block;margin:0 12px 20px;padding:14px;background:var(--sage);color:#fff;border-radius:12px;font-size:15px;font-weight:700;text-align:center}
.cat-hero{background:linear-gradient(150deg,var(--sage-pale) 0%,var(--cream) 100%);padding:40px 24px 56px}
.cat-hero-inner{max-width:1200px;margin:0 auto}
.breadcrumb{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--text-light);margin-bottom:24px;flex-wrap:wrap}
.breadcrumb a{color:var(--sage)}.breadcrumb a:hover{text-decoration:underline}
.bc-sep{color:var(--border-mid)}
.cat-hero-icon{width:64px;height:64px;background:#fff;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:32px;box-shadow:var(--shadow-sm);margin-bottom:18px}
.cat-hero h1{font-family:'Playfair Display',serif;font-size:clamp(30px,4.5vw,46px);font-weight:700;color:var(--text-dark);letter-spacing:-.5px;line-height:1.12;margin-bottom:12px}
.cat-hero p{font-size:17px;color:var(--text-mid);line-height:1.7;max-width:640px}
.cat-hero .count-pill{display:inline-block;margin-top:16px;background:var(--sage-light);color:var(--sage-dark);font-size:13px;font-weight:600;padding:6px 14px;border-radius:20px}
.cat-body{max-width:1200px;margin:0 auto;padding:48px 24px 72px}
.calc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.sub-head{font-family:'Playfair Display',serif;font-size:20px;font-weight:700;color:var(--text-dark);margin:34px 0 14px}
.sub-head:first-of-type{margin-top:0}
.calc-card{background:#fff;border:1.5px solid var(--border);border-radius:var(--r-lg);padding:20px 22px;min-height:138px;display:flex;flex-direction:column;gap:8px;transition:all .22s}
.calc-card:hover{border-color:var(--sage);box-shadow:var(--shadow-lg);transform:translateY(-3px)}
.calc-card-name{font-size:16px;font-weight:700;color:var(--text-dark)}
.calc-card-desc{font-size:13.5px;color:var(--text-mid);line-height:1.55;flex:1}
.calc-card-link{display:flex;align-items:center;gap:6px;font-size:13.5px;font-weight:600;color:var(--sage);transition:gap .2s}
.calc-card:hover .calc-card-link{gap:10px}
.calc-card.soon{background:var(--sage-pale);border-style:dashed;cursor:default;opacity:.85}
.calc-card.soon:hover{border-color:var(--border-mid);box-shadow:none;transform:none}
.calc-card.soon .calc-card-name{color:var(--text-mid)}
.soon-badge{align-self:flex-start;background:var(--sage-light);color:var(--sage-dark);font-size:11px;font-weight:700;padding:3px 10px;border-radius:20px;letter-spacing:.3px}
.back-link{display:inline-flex;align-items:center;gap:6px;margin-top:40px;font-size:14px;font-weight:600;color:var(--sage)}
.site-footer{background:var(--text-dark);color:#94A99A;padding:56px 0 0}
.footer-inner{max-width:1200px;margin:0 auto;padding:0 24px}
.footer-grid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:48px;padding-bottom:48px}
.footer-brand p{font-size:14px;line-height:1.75;max-width:270px;color:#7A958E;margin-top:14px}
.footer-col h5{color:#fff;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.8px;margin-bottom:16px}
.footer-col ul{list-style:none}.footer-col li{margin-bottom:10px}
.footer-col a{font-size:14px;color:#7A958E;transition:color .2s}.footer-col a:hover{color:#fff}
.footer-bottom{border-top:1px solid rgba(255,255,255,.08);padding:24px 0;display:flex;flex-direction:column;gap:6px}
.footer-disclaimer{font-size:12px;color:#5A7568;line-height:1.7}
.footer-copy{font-size:12px;color:#5A7568}
@media(max-width:900px){.footer-grid{grid-template-columns:1fr 1fr}.footer-brand{grid-column:1/-1}}
@media(max-width:660px){.nav-links,.nav-btn{display:none}.nav-hamburger{display:flex}}
@media(max-width:520px){.footer-grid{grid-template-columns:1fr}}
"""

NAV = '''<nav class="site-nav">
  <div class="nav-inner">
    <a href="../index.html" class="nav-logo">
      <img src="../calculators/assets/logo.png" alt="SageMyHealth" style="height:54px;width:auto;object-fit:contain"/>
    </a>
    <ul class="nav-links">
      <li><a href="../index.html#categories">Calculators</a></li>
      <li><a href="../about.html">About</a></li>
      <li><a href="../blog.html">Health Guides</a></li>
    </ul>
    <a href="../index.html#categories" class="nav-btn">Browse All</a>
    <button class="nav-hamburger" id="nav-hamburger" onclick="openMobileMenu()" aria-label="Open navigation menu" aria-expanded="false"><span></span><span></span><span></span></button>
  </div>
</nav>
<div class="mobile-menu" id="mobile-menu" role="dialog" aria-modal="true" aria-label="Site navigation">
  <div class="mobile-overlay" onclick="closeMobileMenu()"></div>
  <div class="mobile-drawer">
    <div class="mobile-drawer-head"><span class="mobile-drawer-logo">SageMyHealth</span><button class="mobile-close" onclick="closeMobileMenu()" aria-label="Close menu">&#x2715;</button></div>
    <nav class="mobile-nav-links">
      <a href="../index.html#categories" class="mobile-nav-link" onclick="closeMobileMenu()"><span class="mobile-link-icon">&#x1F9EE;</span>Calculators</a>
      <a href="../about.html" class="mobile-nav-link" onclick="closeMobileMenu()"><span class="mobile-link-icon">&#x1F49A;</span>About</a>
      <a href="../blog.html" class="mobile-nav-link" onclick="closeMobileMenu()"><span class="mobile-link-icon">&#x1F4D6;</span>Health Guides</a>
    </nav>
    <a href="../index.html#categories" class="mobile-browse-btn" onclick="closeMobileMenu()">Browse All Calculators &#x2192;</a>
  </div>
</div>'''

FOOTER = '''<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="../calculators/assets/logo-white.png" alt="SageMyHealth" style="height:45px;width:auto;object-fit:contain"/>
        <p>Free, trusted health calculators with warm guidance — helping you understand your numbers.</p>
      </div>
      <div class="footer-col"><h5>Calculators</h5><ul>
        <li><a href="../calculators/bmi.html">BMI</a></li>
        <li><a href="../calculators/tdee.html">Daily Calories</a></li>
        <li><a href="../calculators/period-tracker.html">Period Tracker</a></li>
        <li><a href="../calculators/blood-glucose.html">Blood Glucose</a></li>
        <li><a href="../calculators/heart-rate.html">Heart Rate</a></li>
      </ul></div>
      <div class="footer-col"><h5>Categories</h5><ul>
        <li><a href="weight-body.html">Weight &amp; Body</a></li>
        <li><a href="womens-health.html">Women's Health</a></li>
        <li><a href="mental-health.html">Mental Health</a></li>
        <li><a href="nutrition-diet.html">Nutrition &amp; Diet</a></li>
      </ul></div>
      <div class="footer-col"><h5>Info</h5><ul>
        <li><a href="../about.html">About Us</a></li>
        <li><a href="../privacy.html">Privacy Policy</a></li>
        <li><a href="../terms.html">Terms of Use</a></li>
      </ul></div>
    </div>
    <div class="footer-bottom">
      <p class="footer-disclaimer"><strong style="color:#7A958E">Medical Disclaimer:</strong> SageMyHealth calculators are for informational purposes only and are not a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified healthcare provider.</p>
      <p class="footer-copy">© 2026 SageMyHealth.com — All rights reserved.</p>
    </div>
  </div>
</footer>'''

SCRIPT = '''<script>
function openMobileMenu(){document.getElementById('mobile-menu').classList.add('open');document.body.style.overflow='hidden';}
function closeMobileMenu(){document.getElementById('mobile-menu').classList.remove('open');document.body.style.overflow='';}
document.addEventListener('keydown',function(e){if(e.key==='Escape')closeMobileMenu();});
</script>'''

def esc(s): return html.escape(s, quote=True)

def live_card(c):
    return (f'        <a href="../calculators/{c["file"]}" class="calc-card">\n'
            f'          <div class="calc-card-name">{c["title"]}</div>\n'
            f'          <div class="calc-card-desc">{c["blurb"]}</div>\n'
            f'          <div class="calc-card-link">Open calculator <span>&#8594;</span></div>\n'
            f'        </a>')

def soon_card(c):
    return ('        <div class="calc-card soon" aria-disabled="true">\n'
            f'          <div class="calc-card-name">{c["title"]}</div>\n'
            f'          <div class="calc-card-desc">{c["blurb"]}</div>\n'
            '          <span class="soon-badge">Coming soon</span>\n'
            '        </div>')

def jsonld(cat, live):
    li = ",\n".join(
        f'        {{ "@type": "ListItem", "position": {i+1}, "name": "{esc(c["title"])}", "url": "{DOMAIN}/calculators/{c["file"]}" }}'
        for i, c in enumerate(live))
    return f'''  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    "name": "{esc(cat["name"])} Calculators",
    "url": "{DOMAIN}/categories/{cat["slug"]}.html",
    "isPartOf": {{ "@type": "WebSite", "name": "SageMyHealth", "url": "{DOMAIN}/" }},
    "breadcrumb": {{ "@type": "BreadcrumbList", "itemListElement": [
        {{ "@type": "ListItem", "position": 1, "name": "Home", "item": "{DOMAIN}/" }},
        {{ "@type": "ListItem", "position": 2, "name": "{esc(cat["name"])}", "item": "{DOMAIN}/categories/{cat["slug"]}.html" }} ] }},
    "mainEntity": {{ "@type": "ItemList", "itemListElement": [
{li}
    ] }}
  }}
  </script>'''

def build_category_page(cat):
    slug, name, emoji, intro = cat["slug"], cat["name"], cat["emoji"], cat["intro"]
    name_esc = name.replace("&", "&amp;")
    live = live_in(slug); soon = soon_in(slug)
    def _grid(cs):
        return '  <div class="calc-grid">\n' + "\n".join(live_card(c) for c in cs) + '\n  </div>'
    subs = cat.get("subgroups")
    if subs:
        insub = set(f for sg in subs for f in sg["files"])
        blocks = []
        leftover = [c for c in live if c["file"] not in insub]  # e.g. cross-listed calcs
        if leftover:
            blocks.append(_grid(leftover))
        for sg in subs:
            order = {f: i for i, f in enumerate(sg["files"])}
            cs = sorted((c for c in live if c["file"] in order), key=lambda c: order[c["file"]])
            if cs:
                blocks.append(f'  <h2 class="sub-head">{sg["label"].replace("&","&amp;")}</h2>\n' + _grid(cs))
        body_html = "\n".join(blocks)
    else:
        cards = "\n".join(live_card(c) for c in live)
        if soon: cards += ("\n" if cards else "") + "\n".join(soon_card(c) for c in soon)
        body_html = '  <div class="calc-grid">\n' + cards + '\n  </div>'
    n = len(live); count_txt = f"{n} calculator" + ("" if n == 1 else "s")
    canon = f"{DOMAIN}/categories/{slug}.html"
    desc = f"Browse all {n} {name} calculator" + ("" if n == 1 else "s") + f" on SageMyHealth. {intro}"
    desc_attr = esc(desc)
    kw = f"{name.lower()} calculators, " + ", ".join(c["title"].lower() for c in live)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name_esc} Calculators — SageMyHealth</title>
  <meta name="description" content="{desc_attr}" />
  <meta name="keywords" content="{esc(kw)}" />
  <meta name="robots" content="index, follow, max-image-preview:large" />
  <link rel="canonical" href="{canon}" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="SageMyHealth" />
  <meta property="og:title" content="{name_esc} Calculators" />
  <meta property="og:description" content="{desc_attr}" />
  <meta property="og:url" content="{canon}" />
  <meta property="og:image" content="{DOMAIN}/calculators/assets/logo.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{name_esc} Calculators" />
  <meta name="twitter:description" content="{desc_attr}" />
  <meta name="twitter:image" content="{DOMAIN}/calculators/assets/logo.png" />
{jsonld(cat, live)}
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Playfair+Display:wght@700&display=swap" rel="stylesheet" />
  <style>{CSS}</style>
</head>
<body>
{NAV}
<header class="cat-hero">
  <div class="cat-hero-inner">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="../index.html">Home</a>
      <span class="bc-sep">&#8250;</span>
      <a href="../index.html#categories">Categories</a>
      <span class="bc-sep">&#8250;</span>
      <span>{name_esc}</span>
    </nav>
    <div class="cat-hero-icon">{emoji}</div>
    <h1>{name_esc} Calculators</h1>
    <p>{intro}</p>
    <span class="count-pill">{count_txt}</span>
  </div>
</header>
<main class="cat-body">
{body_html}
  <a href="../index.html#categories" class="back-link">&#8592; Browse all categories</a>
</main>
{FOOTER}
{SCRIPT}
</body>
</html>'''

# ---------- 1. category hub pages ----------
os.makedirs(os.path.join(ROOT, "categories"), exist_ok=True)
for cat in CATS:
    open(os.path.join(ROOT, "categories", cat["slug"] + ".html"), "w", encoding="utf-8").write(build_category_page(cat))
print(f"Generated {len(CATS)} category hub pages")

# ---------- 2. homepage category grid + stats ----------
idx_path = os.path.join(ROOT, "index.html")
idx = open(idx_path, encoding="utf-8").read()
def _cat_card(cat):
    n = len(live_in(cat["slug"]))
    label = f"{n} calculator" + ("" if n == 1 else "s")
    nm = cat["name"].replace("&", "&amp;")
    return f'      <a href="categories/{cat["slug"]}.html" class="cat-card"><div class="cat-icon-wrap">{cat["emoji"]}</div><div><div class="cat-info-name">{nm}</div><div class="cat-info-count">{label}</div></div><div class="cat-arrow">&#8594;</div></a>'

cards = []
group_order = GROUPS or [None]
for g in group_order:
    members = [c for c in CATS if (c.get("group") == g)] if g is not None else CATS
    if not members:
        continue
    if g:
        cards.append(f'      <div class="cat-group-head">{g.replace("&","&amp;")}</div>')
    cards.extend(_cat_card(c) for c in members)
grid_html = "\n".join(cards)
idx_new = re.sub(r'(<div class="category-grid">)(.*?)(</div>\s*</div>\s*</section>)',
                 lambda m: m.group(1) + "\n" + grid_html + "\n    " + m.group(3),
                 idx, count=1, flags=re.S)
n_live = sum(1 for c in CALCS if c["status"] == "live")
idx_new = re.sub(r'(<div class="stat-num">)\d+(</div><div class="stat-label">Free calculators</div>)',
                 lambda m: m.group(1) + str(n_live) + m.group(2), idx_new, count=1)
idx_new = re.sub(r'(<div class="stat-num">)\d+(</div><div class="stat-label">Health categories</div>)',
                 lambda m: m.group(1) + str(len(CATS)) + m.group(2), idx_new, count=1)

# homepage search index — built from the manifest so every calculator is findable
pairs = {}
for c in CALCS:
    if c["status"] != "live":
        continue
    terms = SEARCH.get(c["file"]) or [c["title"].split()[0].lower()]
    for t in terms:
        pairs.setdefault(t, "calculators/" + c["file"])
for t, tgt in CAT_SEARCH.items():
    pairs.setdefault(t, tgt)
# longer, more specific phrases must be tested before short general ones (substring match)
ordered = sorted(pairs.items(), key=lambda kv: -len(kv[0]))
search_lines = ",\n".join("      '%s':'%s'" % (t.replace("'", "\\'"), tgt) for t, tgt in ordered)
search_js = "var map = {\n" + search_lines + "\n    }"
idx_new, n_sub = re.subn(r'var map = \{.*?\n    \}', search_js, idx_new, count=1, flags=re.S)
open(idx_path, "w", encoding="utf-8").write(idx_new)
print(f"Updated homepage grid ({len(CATS)} cards) + stats ({n_live} calculators) + search ({len(pairs)} terms, replaced={n_sub})")

# ---------- 3. retired category redirect stubs ----------
for old, new in RETIRED.items():
    stub = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Moved — SageMyHealth</title>
  <link rel="canonical" href="{DOMAIN}/categories/{new}.html" />
  <meta http-equiv="refresh" content="0; url=./{new}.html" />
  <meta name="robots" content="noindex, follow" />
  <script>location.replace("./{new}.html");</script>
</head>
<body>This category has moved. <a href="./{new}.html">Continue &#8594;</a></body>
</html>'''
    open(os.path.join(ROOT, "categories", old + ".html"), "w", encoding="utf-8").write(stub)
print(f"Wrote {len(RETIRED)} retired-category redirect stub(s)")

# ---------- 4. sitemap: prune retired categories, add missing current entries ----------
sm_path = os.path.join(ROOT, "sitemap.xml")
sm = open(sm_path, encoding="utf-8").read()
sm_orig = sm
for old in RETIRED:
    sm = re.sub(r'\s*<url>\s*<loc>' + re.escape(DOMAIN) + r'/categories/' + re.escape(old) + r'\.html</loc>.*?</url>',
                '', sm, flags=re.S)
add = ""
for cat in CATS:
    if f"categories/{cat['slug']}.html" not in sm:
        add += f'  <url>\n    <loc>{DOMAIN}/categories/{cat["slug"]}.html</loc>\n    <lastmod>2026-07-03</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n'
for c in CALCS:
    if c["status"] == "live" and f'calculators/{c["file"]}' not in sm:
        add += f'  <url>\n    <loc>{DOMAIN}/calculators/{c["file"]}</loc>\n    <lastmod>2026-07-03</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>\n'
if add:
    sm = sm.replace("</urlset>", add + "</urlset>")
if sm != sm_orig:
    open(sm_path, "w", encoding="utf-8").write(sm)
    print(f"Sitemap updated (pruned {len(RETIRED)} retired, added {add.count('<url>')})")
else:
    print("Sitemap already complete")
