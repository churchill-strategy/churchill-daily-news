"""Print a compact outline of a saved live page's code blocks: headings, text, lists, tables,
buttons, links, images and forms. python3 extract.py /home/claude/site-pages/services.html"""
import sys, re
from bs4 import BeautifulSoup, NavigableString

SKIP = {"script", "style", "noscript", "svg", "template"}


def walk(el, out, depth=0):
    for c in el.children:
        if isinstance(c, NavigableString) or c.name in SKIP:
            continue
        cls = " ".join(c.get("class", []))
        if c.name in ("h1", "h2", "h3", "h4"):
            out.append(f"{c.name.upper()}: {txt(c)}")
        elif c.name == "p" or (c.name in ("div", "span") and c.get_text(strip=True) and not c.find(["p", "h1", "h2", "h3", "h4", "li", "div", "table", "form", "img"]) and len(txt(c)) > 2):
            s = txt(c)
            if s:
                out.append(f"{'·' + cls.split()[0] if cls else ''} {s}".strip())
        elif c.name in ("ul", "ol"):
            for li in c.find_all("li", recursive=False):
                out.append(f"  - {txt(li)}")
        elif c.name == "table":
            for tr in c.find_all("tr"):
                out.append("  | " + " | ".join(txt(td) for td in tr.find_all(["th", "td"])))
        elif c.name == "details":
            s = c.find("summary")
            out.append(f"Q: {txt(s) if s else ''}")
            out.append(f"A: {txt(c).replace(txt(s) if s else '', '', 1).strip()}")
        elif c.name == "form":
            out.append(f"[FORM action={c.get('action')} fields={[i.get('name') or i.get('type') for i in c.find_all(['input','select','textarea'])]}]")
        elif c.name == "img":
            out.append(f"[IMG {c.get('src') or c.get('data-src')} alt={c.get('alt')!r}]")
        elif c.name == "a" and c.get_text(strip=True):
            out.append(f"[LINK {txt(c)} -> {c.get('href')}]")
        elif c.name == "iframe":
            out.append(f"[IFRAME {c.get('src')}]")
        else:
            if c.name in ("section",) or "calendly" in cls:
                out.append(f"--- <{c.name} class={cls!r} id={c.get('id')!r}>")
            walk(c, out, depth + 1)
        if c.name == "p" and c.find("a"):
            for a in c.find_all("a"):
                if a.get_text(strip=True):
                    out.append(f"    [LINK {txt(a)} -> {a.get('href')}]")


def txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True))


s = BeautifulSoup(open(sys.argv[1], encoding="utf-8", errors="ignore").read(), "lxml")
title = s.find("title")
print("TITLE:", title.get_text(strip=True) if title else "")
for b in s.select("#page .sqs-block.website-component-block, #page .sqs-block.code-block"):
    print("===== BLOCK", " ".join(b.get("class", []))[:60])
    out = []
    walk(b, out)
    dedup, seen = [], set()
    for line in out:
        k = line.strip()
        if k.startswith("[LINK") and k in seen:
            continue
        seen.add(k)
        if not dedup or dedup[-1] != line:
            dedup.append(line)
    print("\n".join(dedup))
