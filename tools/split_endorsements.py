"""
Split the 70 endorsement cards out of index.html into a standalone
/endorsements page, and shrink the homepage section to a featured
6-card showcase. Also extract short quotes for the hero marquee.

Run from the site root:  python tools/split_endorsements.py
Idempotent: reads the current index.html each run.
"""
import re, html, io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index.html")

with io.open(IDX, encoding="utf-8") as f:
    src = f.read()

# ---------------------------------------------------------------- locate
start = src.index('<section class="section endorse" id="endorsements">')
end_marker = '<section class="section readers-blog" id="readers-blog">'
end = src.index(end_marker)
section = src[start:end]

# On re-runs the 70 cards live in endorsements.html (the homepage keeps
# only the featured-6 showcase), so read them from there instead.
already_split = 'class="endorse-card' not in section
EO = os.path.join(ROOT, "endorsements.html")
if already_split:
    with io.open(EO, encoding="utf-8") as f:
        eo_src = f.read()
    m = re.search(r'<div class="endorse-list">(.*?)<div class="eo-cta">', eo_src, re.S)
    section = m.group(1) if m else eo_src

# ---------------------------------------------------------------- parse cards
card_re = re.compile(r'<article class="endorse-card[^"]*" id="(endorse-[^"]+)">(.*?)</article>', re.S)
cards = []
for m in card_re.finditer(section):
    cid, inner = m.group(1), m.group(2)
    name_m = re.search(r'<h3 class="endorse-name">(.*?)</h3>', inner, re.S)
    role_m = re.search(r'<p class="endorse-role">(.*?)</p>', inner, re.S)
    body_m = re.search(r'<div class="endorse-body">(.*?)</div>', inner, re.S)
    cards.append({
        "id": cid,
        "name": name_m.group(1).strip() if name_m else "",
        "role": role_m.group(1).strip() if role_m else "",
        "body": body_m.group(1).strip() if body_m else "",
        "raw": m.group(0),
    })

assert len(cards) >= 70, f"expected at least 70 cards, found {len(cards)}"
print(f"parsed {len(cards)} endorsement cards")

# ---------------------------------------------------------------- quote extraction
def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return html.unescape(re.sub(r"\s+", " ", s)).strip()

def first_words(text, n=50):
    """First n words of the endorsement text (user request: show the
    opening 50 words of each endorsement in the hero marquee)."""
    text = (text or "").strip()
    if not text:
        return ""
    words = text.split()
    if len(words) <= n:
        return text
    return " ".join(words[:n]) + " ..."

quotes = []
for c in cards:
    plain = strip_tags(c["body"])
    quotes.append({"id": c["id"], "name": strip_tags(c["name"]), "quote": first_words(plain, 50)})
print("extracted quotes:", sum(1 for q in quotes if q["quote"]))

# featured six = first six cards (TOC order is already curated)
FEATURED = cards[:6]

# ---------------------------------------------------------------- endorsements.html
if not already_split:
    toc = re.search(r'(<nav class="endorse-toc".*?</nav>)', section, re.S)
    toc_html = toc.group(1) if toc else ""
    toc_html = toc_html.replace(
        "click a name to read the full endorsement - 点击姓名查看推荐语全文",
        "click a name to jump to the full endorsement - 点击姓名跳到推荐语全文")

    all_cards = "\n".join(c["raw"] for c in cards)

    jsonld = '''<script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@graph": [
        {
          "@type": "Article",
          "@id": "https://rudao.org/endorsements#article",
          "headline": "Reader Reviews and Endorsements - RuDao: Beyond The Art of War",
          "description": "70 endorsements and reader reviews of the bilingual book RuDao (儒道) by Tony Tong - economists, professors, legislators, investors and Confucian scholars.",
          "inLanguage": ["en","zh"],
          "author": {"@type":"Person","name":"Tony Tong","alternateName":"唐仪","url":"https://TonyTong.cc"},
          "isPartOf": {"@type":"Book","name":"RuDao","alternateName":"儒道","url":"https://rudao.org/"},
          "about": ["Book reviews","Reader endorsements","RuDao","Confucian business ethics"]
        },
        {
          "@type": "BreadcrumbList",
          "itemListElement": [
            {"@type":"ListItem","position":1,"name":"RuDao 儒道","item":"https://rudao.org/"},
            {"@type":"ListItem","position":2,"name":"Endorsements 推荐语","item":"https://rudao.org/endorsements"}
          ]
        }
      ]
    }
    </script>'''

    page = f'''<!DOCTYPE html>
    <html lang="en">
    <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Reader Reviews and Endorsements - RuDao: Beyond The Art of War by Tony Tong</title>
    <meta name="description" content="70 reader endorsements of RuDao (儒道) by Tony Tong (唐仪) - from Professor Kuang-Shih Yeh, Dr JiaMing Zhu, Liu Yang, Professor Yang Wang and other economists, professors, legislators, investors and Confucian scholars." />
    <meta name="keywords" content="RuDao book reviews, RuDao endorsements, Tony Tong book testimonial, 儒道 书评, 儒道 推荐语, 读者评价, Confucian business book reviews" />
    <meta name="author" content="Tony Tong (唐仪) - https://TonyTong.cc" />
    <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />
    <link rel="canonical" href="https://rudao.org/endorsements" />
    <link rel="alternate" href="https://rudao.org/endorsements" hreflang="en" />
    <link rel="alternate" href="https://rudao.org/endorsements" hreflang="zh-Hans" />
    <link rel="alternate" href="https://rudao.org/endorsements" hreflang="x-default" />
    <link rel="author" href="https://TonyTong.cc" />
    <meta property="og:type" content="article" />
    <meta property="og:title" content="Reader Reviews and Endorsements - RuDao: Beyond The Art of War" />
    <meta property="og:description" content="70 endorsements and reader reviews of the bilingual book RuDao (儒道) by Tony Tong." />
    <meta property="og:url" content="https://rudao.org/endorsements" />
    <meta property="og:image" content="https://rudao.org/assets/rudao-cover-primary.jpg" />
    <link rel="stylesheet" href="css/styles.css?v=20261129a" />
    <style>
        body {{ background: #faf7f0; color: #1a1a1a; margin: 0; }}
        .eo-bar {{ border-bottom: 1px solid #e8e0cf; background: #faf7f0; position: sticky; top: 0; z-index: 20; }}
        .eo-bar-in {{ max-width: 860px; margin: 0 auto; padding: 14px 24px; display: flex; justify-content: space-between; align-items: baseline; gap: 16px; }}
        .eo-brand {{ font-family: var(--font-serif-en); font-size: 1.25rem; color: #0a0a0a; text-decoration: none; letter-spacing: .04em; }}
        .eo-back {{ font-family: var(--font-sans); font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; color: #a93226; text-decoration: none; }}
        .eo-wrap {{ max-width: 860px; margin: 0 auto; padding: 56px 24px 40px; }}
        .eo-kicker {{ font-family: var(--font-sans); font-size: .74rem; letter-spacing: .18em; text-transform: uppercase; color: #a93226; margin: 0 0 14px; }}
        h1.eo-h1 {{ font-family: var(--font-serif-en); font-weight: normal; font-size: clamp(1.9rem, 4.4vw, 2.9rem); line-height: 1.18; margin: 0 0 18px; color: #0a0a0a; }}
        .eo-lead {{ font-family: var(--font-serif-en-body); font-size: 1.18rem; line-height: 1.62; color: #3a3a3a; margin: 0 0 36px; }}
        .eo-cta {{ margin: 44px 0 0; padding: 26px 24px; background: #f3ede1; border-radius: 4px; }}
        .eo-cta p {{ font-family: var(--font-serif-en-body); font-size: 1.05rem; line-height: 1.6; margin: 0 0 12px; color: #3a3a3a; }}
        .eo-cta a {{ color: #a93226; }}
        .eo-foot {{ max-width: 860px; margin: 0 auto; padding: 0 24px 64px; font-family: var(--font-sans); font-size: .78rem; line-height: 1.7; color: #6b6b6b; }}
        .eo-foot a {{ color: #6b6b6b; }}
        .zh {{ font-family: var(--font-cn); }}
        @media (max-width: 560px) {{ .eo-wrap {{ padding-top: 36px; }} }}
    </style>
    {jsonld}
        <link rel="stylesheet" href="/css/classics.css?v=20261109f" />
        <link rel="icon" href="/favicon.ico" sizes="48x48">
        <link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32.png">
        <link rel="icon" type="image/png" sizes="192x192" href="/assets/img/icon-192.png">
        <link rel="apple-touch-icon" sizes="180x180" href="/assets/img/apple-touch-icon.png">
    <!-- GA4 - Google Analytics -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-RGB4VR25DC"></script>
    <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-RGB4VR25DC');
    </script>
    </head>
    <body>

    <div class="eo-bar">
        <div class="eo-bar-in">
            <a href="/" class="eo-brand">RuDao <span class="zh">儒道</span></a>
            <a href="/" class="eo-back">&larr; Full book 全书</a>
        </div>
    </div>

    <div class="eo-wrap">
        <p class="eo-kicker">Reader Reviews 推荐语</p>
        <h1 class="eo-h1">70 Endorsements - Reader Reviews, Testimonials &amp; Blurbs</h1>
        <p class="eo-lead">What economists, professors, legislators, investors, Confucian scholars and readers say about <em>RuDao: Beyond The Art of War</em> <span class="zh">儒道：超越孙子兵法</span> by Tony Tong <span class="zh">唐仪</span>.</p>
        {toc_html}
        <div class="endorse-list">
    {all_cards}
        </div>
        <div class="eo-cta">
            <p><strong>Read the book behind these endorsements.</strong></p>
            <p><a href="https://www.amazon.com/dp/B0HN7VS2HZ" target="_blank" rel="noopener noreferrer">Order on Amazon &rarr;</a> &nbsp;·&nbsp; <a href="/">Read the full book free on RuDao.org &rarr;</a> &nbsp;·&nbsp; <a href="/#readers-blog">Leave your own review in the Readers&#x27; Blog 读者博客 &rarr;</a></p>
        </div>
    </div>

    <div class="eo-foot">
        <p>RuDao - Beyond The Art of War · Bilingual English / 中文 · by Tony Tong 唐仪 · <a href="https://TonyTong.cc" target="_blank" rel="noopener noreferrer">TonyTong.cc</a></p>
    </div>

    <script src="/js/zh-wrap.js?v=20261109f"></script>
    <script src="/js/nav-sitemap.js" defer></script>
    </body>
    </html>
    '''

    out_path = os.path.join(ROOT, "endorsements.html")
    with io.open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes)")

# ---- homepage showcase (only when this run does the split)
if not already_split:

    # ---------------------------------------------------------------- homepage showcase
    def one_line(body_text, maxlen=170):
        q = first_english_sentence(body_text, maxlen) or first_chinese_clause(body_text, 60) or ""
        return q

    featured_html = []
    for c in FEATURED:
        line = html.escape(one_line(strip_tags(c["body"]), 180), quote=False)
        nm = c["name"]; rl = c["role"]
        featured_html.append(f'''                    <article class="endorse-featured-card">
                            <h3 class="endorse-name">{nm}</h3>
                            <p class="endorse-role">{rl}</p>
                            <p class="endorse-featured-line">&ldquo;{line}&rdquo;</p>
                            <a class="endorse-featured-more" href="/endorsements#{c["id"]}">Read full endorsement 阅读全文 &rarr;</a>
                        </article>''')

    showcase = f'''    <section class="section endorse" id="endorsements">
            <div class="chapter-band" aria-hidden="true"></div>
            <div class="container">
                <div class="section-head">
                    <span class="section-num">XIII.</span>
                    <h2 class="section-title">Reader Reviews - Endorsements</h2>
                    <p class="section-subtitle">70 Endorsements - Reader reviews / Testimonials / Ratings 读者评语 &nbsp;-&nbsp; Endorsements / Blurbs 推荐语</p>
                </div>
                <div class="endorse-featured-grid">
    {chr(10).join(featured_html)}
                </div>
                <p class="endorse-all-link"><a href="/endorsements" class="btn btn-primary">View all 70 Endorsements 查看全部推荐语 &rarr;</a></p>
            </div>
        </section>

        '''

    new_src = src[:start] + showcase + src[end:]
else:
    # homepage already split - only refresh the marquee quote data
    new_src = src

# quote data for the hero marquee (embedded as JSON)
import json as _json
qdata = [{k: q[k] for k in ("id", "name", "quote")} for q in quotes if q["quote"]]
data_script = "<script>window.ENDORSE_QUOTES=" + _json.dumps(qdata, ensure_ascii=False) + ";</script>"
if "window.ENDORSE_QUOTES=" in new_src:
    # re-run: replace the existing data script (two-row marquee block)
    new_src = re.sub(r"<script>window\.ENDORSE_QUOTES=\[.*?\];</script>", data_script, new_src, count=1, flags=re.S)
else:
    new_src = new_src.replace(
        "<!-- ==== HERO MARQUEE DATA ==== -->",
        data_script)

with io.open(IDX, "w", encoding="utf-8", newline="\n") as f:
    f.write(new_src)
print(f"rewrote {IDX}: {os.path.getsize(IDX)} bytes, {len(qdata)} marquee quotes injected")
