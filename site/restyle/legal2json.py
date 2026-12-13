"""Turn a live legal page (terms, privacy, accessibility) into a template outline, wording untouched."""
import json, re, sys
from bs4 import BeautifulSoup
slug, src = sys.argv[1], sys.argv[2]
s = BeautifulSoup(open(src, encoding="utf-8").read(), "lxml")
root = s.select_one("#page .sqs-block.website-component-block [class*=csx-]")
hero = root.select_one("section.hero")
eyebrow = hero.select_one(".kicker, .cue, p")
lead = hero.select_one(".lede, p.lede") or hero.find_all("p")[1]
secs, toc = [], []
for i, c in enumerate(root.select("section.clause")):
    no = c.select_one(".no").get_text(strip=True)
    body = c.select_one(".body") or c
    h2 = body.find("h2")
    title = h2.get_text(" ", strip=True).replace("⁠", "")
    h2.decompose()
    for t in body.find_all(True):
        for a in ("class", "style"):
            t.attrs.pop(a, None)
    html = "".join(str(x) for x in body.contents).replace("⁠", "")
    secs.append({"type": "raw", "id": c["id"], "bg": "sd" if i % 2 else "pp", "eyebrow": no, "number": False, "h2": title, "cls": "prose legal", "narrow": True, "html": html})
    toc.append([f"[{no.replace('§ ', '')} · {title}](#{c['id']})"])
o = {"page": slug.title(),
     "cover": {"eyebrow": eyebrow.get_text(" ", strip=True), "h1": hero.find("h1").get_text(" ", strip=True),
               "lead": lead.get_text(" ", strip=True), "link": {"label": "Jump to the contents", "href": "#contents"}},
     "sections": [{"type": "table", "id": "contents", "eyebrow": f"Contents · {len(toc)} sections", "number": False, "h2": "Contents.", "head": ["Section"], "rows": toc}] + secs +
                 [{"type": "close", "eyebrow": "Questions", "h2": "Questions? *Ask Winston.*", "lead": "winston.pon@churchillstrategy.ca · 780-708-2807",
                   "cta": {"label": "Email Winston", "href": "mailto:winston.pon@churchillstrategy.ca"}, "link": {"label": "Call 780-708-2807", "href": "tel:+17807082807"}}]}
json.dump(o, open(f"pages/{slug}.json", "w"), indent=1, ensure_ascii=False)
print(slug, len(secs), o["cover"]["eyebrow"], "|", o["cover"]["lead"][:120])
