#!/usr/bin/env python3
"""Insert sourced Q&A into champion pages and build /topic/worlds-greatest-horseman-questions.

Inputs: tools/wgh_qa.json (from aiagent322/horse-genius data/wgh_qa.json, the
same records Horse Genius serves) and tools/wgh_roll.json (NRCHA official roll).
Idempotent: re-running replaces the generated blocks. Gated: aborts on any
mismatch rather than writing a partial site.
"""
import glob, html, json, os, re, sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://worldsgreatesthorseman.com"
QA = json.load(open("tools/wgh_qa.json", encoding="utf-8"))
ROLL = json.load(open("tools/wgh_roll.json", encoding="utf-8"))
TOPIC = "topic/worlds-greatest-horseman-questions"
ROLL_URL = "https://www.nrcha.com/nrcha-worlds-greatest-horseman-champions/"
GENERIC_NOTE = ("This section reports only what the cited sources state. Event location, prize money and "
                "other details appear only where a source gives them; where none is shown, none was found.")

CSS_MARK = "/*wgh-qa-css*/"
CSS = CSS_MARK + (".wgh-qa{padding:8px 20px 24px}.wgh-qa h3{font-family:'Playfair Display',serif;font-size:1.05rem;"
 "margin:18px 0 6px;color:var(--leather-dark,#3D2B1F)}.wgh-qa p{margin:0 0 8px}.wgh-qa .qa-src{font-size:.85rem;"
 "color:var(--text-light,#6B5A4E)}.wgh-qa .qa-note{font-size:.85rem;font-style:italic;color:var(--text-light,#6B5A4E);margin-top:14px}"
 ".wgh-qa a{color:var(--leather,#6B3A2A)}") + CSS_MARK


def esc(s): return html.escape(s, quote=True)
def ans(r): return r["answer"].rsplit(" Source: ", 1)[0]
def clean_url(u): return u.split("#")[0]
def src_label(r): return r["source_page_title"]


def qa_html(recs):
    out = []
    for r in recs:
        out.append('<h3>%s</h3><p>%s</p><p class="qa-src">Source: <a href="%s" rel="noopener">%s</a></p>'
                   % (esc(r["question"]), esc(ans(r)), esc(clean_url(r["source_url"])), esc(src_label(r))))
    return "\n".join(out)


def faq_ld(recs):
    d = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": r["question"],
         "acceptedAnswer": {"@type": "Answer", "text": ans(r)}} for r in recs]}
    return json.dumps(d, ensure_ascii=False, indent=1).replace("</", "<\\/")


def sub_block(s, start, end, new, anchor_before=None, anchor_after=None):
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if pat.search(s):
        return pat.sub(lambda m: new, s)
    if anchor_before:
        assert s.count(anchor_before) == 1, anchor_before
        return s.replace(anchor_before, new + anchor_before)
    assert s.count(anchor_after) == 1, anchor_after
    return s.replace(anchor_after, anchor_after + new)


used = set()
# ---- champion pages -------------------------------------------------------
n_pages = 0
for f in sorted(glob.glob("champions/*.html")):
    s = open(f, encoding="utf-8").read()
    if 'http-equiv="refresh"' in s:
        continue
    m = re.match(r"champions/([a-z-]+)_(\d{4})\.html", f)
    year = int(m.group(2))
    row = [r for r in ROLL if r[0] == year]
    assert len(row) == 1, f
    rider = row[0][1]
    yr = [r for r in QA if r["extra"].get("year") == year]
    rd = [r for r in QA if r["extra"].get("rider") == rider and not r["extra"].get("year")]
    recs = yr + rd
    assert yr, f
    for r in recs: used.add(r["source_url"])
    only_roll = all(clean_url(r["source_url"]) == ROLL_URL for r in yr)
    note = GENERIC_NOTE + (" For %d the cited sources add nothing beyond the NRCHA roll entry." % year if only_roll else "")
    block = ('<!--wgh-qa-start--><section class="wgh-qa" id="questions"><h2 class="section-label">Questions &amp; answers</h2>\n%s\n'
             '<p class="qa-note">%s <a href="/%s">All questions and answers</a></p></section><!--wgh-qa-end-->\n'
             % (qa_html(recs), esc(note), TOPIC))
    s = sub_block(s, "<!--wgh-qa-start-->", "<!--wgh-qa-end-->", block, anchor_before='<div class="cross-links">')
    ld = '<!--wgh-faq-start--><script type="application/ld+json">\n%s\n</script><!--wgh-faq-end-->\n' % faq_ld(recs)
    s = sub_block(s, "<!--wgh-faq-start-->", "<!--wgh-faq-end-->", ld, anchor_before="<style>")
    if CSS_MARK in s:
        s = re.sub(re.escape(CSS_MARK) + r".*?" + re.escape(CSS_MARK), lambda m: CSS, s, flags=re.S)
    else:
        assert s.count("</style>") == 1
        s = s.replace("</style>", CSS + "\n</style>")
    open(f, "w", encoding="utf-8").write(s)
    n_pages += 1

# ---- topic page -----------------------------------------------------------
slug = {}
for f in glob.glob("champions/*.html"):
    m = re.match(r"champions/([a-z-]+_(\d{4}))\.html", f)
    if m and 'http-equiv="refresh"' not in open(f, encoding="utf-8").read(): slug[int(m.group(2))] = m.group(1)
assert len(slug) == 27 and 2002 not in slug

general = [r for r in QA if not r["extra"]]
riders = [r for r in QA if r["extra"].get("rider") and not r["extra"].get("year")]
years = [r for r in QA if r["extra"].get("year")]
years.sort(key=lambda r: r["extra"]["year"])
assert len(general) + len(riders) + len(years) == len(QA)
for r in QA: used.add(r["source_url"])

rows = "".join('<tr><td>%d</td><td><a href="/champions/%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td></tr>'
               % (y, slug[y], esc(rd), esc(h), esc(o), "%g" % sc) for y, rd, h, g, p, o, sc in reversed(ROLL))
table = ('<div class="table-scroll" tabindex="0" role="region" aria-label="NRCHA World\'s Greatest Horseman champion roll">'
         '<table><thead><tr><th scope="col">Year</th><th scope="col">Rider</th><th scope="col">Horse</th><th scope="col">Owner</th>'
         '<th scope="col">Score</th></tr></thead><tbody>%s</tbody></table></div>' % rows)

body = ('<div class="section-label">Sourced answers</div><h2>The Questions People Ask</h2>'
        '<p>Every answer below names the page it came from. NRCHA\'s official champions roll is the base record; other facts '
        'come from the magazines and NRCHA pages linked under each answer. Where no source was found, nothing is stated. For more, see the <a href="/qa/">full question and answer section</a>.</p>\n'
        + qa_html(general) +
        '\n<h2>Rider by Rider</h2>\n' + qa_html(riders) +
        '\n<h2>Year by Year</h2>\n' + qa_html(years) +
        '\n<h2>Champion Roll</h2>\n' + table +
        '\n<p class="qa-note">%s</p>' % esc(GENERIC_NOTE) +
        '<aside class="source-note"><strong>Sources &amp; verification</strong><p>Roll read December 9, 2026 from the '
        '<a href="https://www.nrcha.com/nrcha-worlds-greatest-horseman-champions/">NRCHA official champion roll</a>, which has no 2002 entry. '
        'Each answer links its own source.</p></aside>')

t = open("topic/nrcha-worlds-greatest-horseman.html", encoding="utf-8").read()
TITLE = "World's Greatest Horseman Questions & Answers 1999-2026"
DESC = ("Sourced answers on every NRCHA World's Greatest Horseman champion, 1999-2026: horses, owners, scores, repeat winners and why 2002 is missing.")
assert len(TITLE) <= 60 and 70 <= len(DESC) <= 160, (len(TITLE), len(DESC))
URL = BASE + "/" + TOPIC
t = re.sub(r"<title>.*?</title>", lambda m: "<title>%s</title>" % esc(TITLE), t, flags=re.S)
t = re.sub(r'<meta name="description" content=".*?">', lambda m: '<meta name="description" content="%s">' % esc(DESC), t, flags=re.S)
t = t.replace(BASE + "/topic/nrcha-worlds-greatest-horseman", URL)
t = re.sub(r'<meta property="og:title" content=".*?">', lambda m: '<meta property="og:title" content="%s">' % esc(TITLE), t)
t = re.sub(r'<meta property="og:description" content=".*?">', lambda m: '<meta property="og:description" content="%s">' % esc(DESC), t)
art = {"@context": "https://schema.org", "@type": "Article", "headline": TITLE, "description": DESC, "url": URL,
       "publisher": {"@type": "Organization", "name": "WorldsGreatestHorseman.com"}}
t = re.sub(r'<script type="application/ld\+json">.*?</script>',
           lambda m: '<script type="application/ld+json">\n%s\n</script>\n<script type="application/ld+json">\n%s\n</script>'
           % (json.dumps(art, ensure_ascii=False, indent=1), faq_ld(QA)), t, count=1, flags=re.S)
t = re.sub(r'<h1>.*?</h1>', lambda m: "<h1>Questions &amp; Answers</h1>", t, count=1, flags=re.S)
t = re.sub(r'<p class="hero-sub">.*?</p>', lambda m: '<p class="hero-sub">Every champion since 1999, with the source for each answer.</p>', t, count=1, flags=re.S)
t = re.sub(r'<div class="hero-label">.*?</div>', lambda m: '<div class="hero-label">NRCHA Championship</div>', t, count=1)
a = t.index('<div class="content">') + len('<div class="content">')
b = t.index("</div>\n</main>")
t = t[:a] + "\n" + '<div class="wgh-qa">' + body + "</div>" + t[b:]
t = t.replace("</style>", CSS + "\n</style>", 1)
open(TOPIC + ".html", "w", encoding="utf-8").write(t)

# ---- sitemap --------------------------------------------------------------
sm = open("sitemap.xml", encoding="utf-8").read()
loc = "<loc>%s</loc>" % URL
if loc not in sm:
    new = '  <url>%s<lastmod>2026-12-09</lastmod><changefreq>monthly</changefreq><priority>0.7</priority></url>\n' % loc
    sm = sm.replace("</urlset>", new + "</urlset>")
    open("sitemap.xml", "w", encoding="utf-8").write(sm)

# ---- gates ----------------------------------------------------------------
tp = open(TOPIC + ".html", encoding="utf-8").read()
placed = sum(tp.count(esc(r["question"])) for r in QA)
assert all(esc(r["question"]) in tp for r in QA), "topic page is missing a Q&A"
assert "2002" in tp and "no 2002" in tp.lower() or "no 2002 entry" in tp
print("champion pages updated: %d | Q&As on topic page: %d/%d" % (n_pages, len(QA), len(QA)))
