#!/usr/bin/env python3
"""Remove event cities that no source read supports.

CONFIRMED years have a city backed by a source (see tools/wgh_qa.json answers and
the notes below). Every other champion page loses the city; the Location stat becomes
the roll's Owner. Idempotent.

  1999 Guthrie OK       Western Horseman, Sept. 1999
  2005 Stephenville TX  Equisearch, March 4, 2005
  2009, 2013 San Angelo TX  Horse Illustrated 2009 preview; NRCHA 2013 news
  2018, 2021, 2022 Fort Worth  NRCHA Reined Cow Horse News (Jan/Feb 2018, Jan/Feb 2021, Jan/Feb 2022)
  2023, 2025 Fort Worth NRCHA Celebration of Champions page ("held annually in Fort Worth")
  2024, 2026 Fort Worth Sports Illustrated Fannation; NRCHA Celebration of Champions page
"""
import glob, html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
CONFIRMED = {1999, 2005, 2009, 2013, 2018, 2021, 2022, 2023, 2024, 2025, 2026}
ROLL = {r[0]: r for r in json.load(open("tools/wgh_roll.json", encoding="utf-8"))}
CITY = r"(?:Guthrie, OK|Stephenville, TX|San Angelo, TX|Amarillo, TX|Fort Worth, TX)"
changed = []
for f in sorted(glob.glob("champions/*.html")):
    s = open(f, encoding="utf-8").read()
    m = re.match(r"champions/[a-z-]+_(\d{4})\.html", f)
    if not m or 'http-equiv="refresh"' in s: continue
    y = int(m.group(1))
    if y in CONFIRMED: continue
    o = s
    s = re.sub(r'(class="champ-year">%d Champion) &middot; %s' % (y, CITY), r"\1", s)
    s = re.sub(r'<div class="stat"><div class="stat-val">[^<]*</div><div class="stat-lbl">Location</div></div>',
               '<div class="stat"><div class="stat-val">%s</div><div class="stat-lbl">Owner</div></div>' % html.escape(ROLL[y][5]), s)
    s = re.sub(r" in (?:Guthrie, Oklahoma|Amarillo, Texas)(?=[,.])", "", s)
    if s != o:
        open(f, "w", encoding="utf-8").write(s); changed.append(f)
# homepage data + JS
t = open("index.html", encoding="utf-8").read(); o = t
def fix(m):
    y = int(m.group(1))
    return m.group(0) if y in CONFIRMED else m.group(0).replace(m.group(2), '"location":""')
t = re.sub(r'\{"year":(\d{4}),.*?("location":"[^"]*")', fix, t)
if "(c.location?" not in t:
  t = t.replace("""<div class="champ-year-loc">'+c.location+'</div>""", """'+(c.location?'<div class="champ-year-loc">'+c.location+'</div>':'')+'""")
  t = t.replace("""'<div class="detail-info-item"><div class="detail-info-label">Location</div><div class="detail-info-value">'+c.location+'</div></div>'""",
              """(c.location?'<div class="detail-info-item"><div class="detail-info-label">Location</div><div class="detail-info-value">'+c.location+'</div></div>':'')""")
if t != o: open("index.html", "w", encoding="utf-8").write(t)
print("champion pages changed:", len(changed), "| index.html changed:", t != o)
