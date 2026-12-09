#!/usr/bin/env python3
"""Replace unsourced narrative bios with text built only from NRCHA's official roll.

The previous bios (1999-2025) carried unsourced claims (venues, hometowns, 'widely regarded',
'permanent home' etc.), some contradicted by sources read on 2026-12-09. Old text stays in git
history. The 2026 homepage narrative is left as it was (not audited). Idempotent.
"""
import glob, html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
R = [tuple(r) for r in json.load(open("tools/wgh_roll.json", encoding="utf-8"))]
SEX = {"M": ", a mare", "S": ", a stallion", "G": ", a gelding"}
ORD = {1: "first", 2: "second", 3: "third"}
sc = lambda x: "%g" % x


def bio(y):
    i = [k for k, r in enumerate(R) if r[0] == y][0]
    _, rider, horse, g, ped, owner, score = R[i]
    ps = ["%s won the %d NRCHA World's Greatest Horseman aboard %s%s (%s), owned by %s, with a score of %s, according to NRCHA's official champions roll."
          % (rider, y, horse, SEX.get(g, ""), ped, owner, sc(score))]
    mine = [r for r in R if r[1] == rider]
    extra = []
    if len(mine) > 1:
        n = [r[0] for r in mine].index(y) + 1
        extra.append("It was %s of %s's %d titles on the roll (%s)." % (ORD[n], rider, len(mine), ", ".join(str(r[0]) for r in mine)))
    same = [r[0] for r in R if r[2].lower().replace("topsails", "topsail") == horse.lower().replace("topsails", "topsail") and r[0] != y]
    if same:
        extra.append("%s also won in %s." % (horse, " and ".join(str(a) for a in same)))
    if i:
        p = R[i - 1]
        gap = " The roll has no 2002 entry." if y == 2003 else ""
        extra.append("The previous champion on the roll is %s on %s (%d).%s" % (p[1], p[2], p[0], gap))
    if extra: ps.append(" ".join(extra))
    return ps


n = 0
for f in sorted(glob.glob("champions/*.html")):
    m = re.match(r"champions/[a-z-]+_(\d{4})\.html", f)
    s = open(f, encoding="utf-8").read()
    if not m or 'http-equiv="refresh"' in s: continue
    y = int(m.group(1))
    new = '<div class="bio-text">\n' + "\n".join("<p>%s</p>" % html.escape(p, quote=False) for p in bio(y)) + "\n      </div>"
    s2 = re.sub(r'<div class="bio-text">.*?\n\s*</div>', lambda mm: new, s, count=1, flags=re.S)
    assert s2 != s or new in s, f
    if s2 != s: open(f, "w", encoding="utf-8").write(s2); n += 1

t = open("index.html", encoding="utf-8").read(); o = t
out = []
for l in t.split("\n"):
    mm = re.match(r'(\{"year":(\d{4}),.*)$', l)
    if mm and int(mm.group(2)) != 2026:
        tail = "," if l.rstrip().endswith(",") else ""
        d = json.loads(l.rstrip().rstrip(","))
        d["narrative"] = " ".join(bio(d["year"]))
        l = json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
    out.append(l)
t = "\n".join(out)
if t != o: open("index.html", "w", encoding="utf-8").write(t)
print("champion pages rewritten:", n, "| index.html changed:", t != o)
