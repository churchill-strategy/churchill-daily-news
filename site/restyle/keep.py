"""Save the working parts of a live page for the template rebuild: chosen elements (by CSS selector),
plus the page's own <style> and its functional scripts (old-layout animation scripts are left out).
python3 keep.py <slug> <saved page> <name>=<selector> ..."""
import sys, re
from bs4 import BeautifulSoup
slug, src, picks = sys.argv[1], sys.argv[2], sys.argv[3:]
R = "pages/raw/"
s = BeautifulSoup(open(src, encoding="utf-8").read(), "lxml")
bl = s.select("#page .sqs-block.website-component-block, #page .sqs-block.code-block")
ANIM = ("__csMotion", "__clCreative", "btd-anim", "dataset.csxDone", 'getElementById("csx-')
for p in picks:
    name, sel = p.split("=", 1)
    els = [e for b in bl for e in b.select(sel)]
    open(R + f"{slug}-{name}.html", "w").write("\n".join(str(e) for e in els))
    print(name, sel, len(els), sum(len(str(e)) for e in els))
styles = [str(x) for b in bl for x in b.select("style")]
open(R + f"{slug}-style.html", "w").write("\n".join(styles))
js = [x for b in bl for x in b.select("script") if x.get("type") not in ("application/ld+json", "application/json") and not x.get("src") and not any(a in x.text[:400] for a in ANIM)]
open(R + f"{slug}-scripts.html", "w").write("\n".join(str(x) for x in js))
print("styles", len(styles), sum(map(len, styles)), "scripts", len(js), [re.sub(r"\s+", " ", x.text[:80]) for x in js])
