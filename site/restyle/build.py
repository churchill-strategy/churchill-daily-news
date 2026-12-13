"""Build template-layout code blocks for churchillstrategy.ca from short page outlines.

Each outline is site/restyle/pages/<slug>.json; output goes to site/restyle/out/<slug>.html,
one Squarespace code block per page. Styles come from kit.css, which the footer loads once
(<style id="cs-kit-css">), so pages carry markup only.

python3 build.py            build every outline
python3 build.py services   build one
"""
import html, json, sys, pathlib, re

ROOT = pathlib.Path(__file__).parent
CAL = "https://calendly.com/churchillstrategy/20-minute-call?utm_source=churchillstrategy.ca&utm_medium=website&utm_campaign={slug}&utm_content={where}"
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
BANNED = ["—", "– ", " - "]  # em dash, spaced en dash, spaced hyphen


SLUG = ""


def t(s):
    """Inline text: escape, then allow **bold**, *em* and [label](href)."""
    s = html.escape((s or "").replace("{slug}", SLUG), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    return re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', s)


def head(s, tag="h2", idx=None):
    """Heading with an optional gold <em> tail: "Main text. *Gold tail.*" """
    return f"<{tag}{f' id=\"{idx}\"' if idx else ''}>{t(s)}</{tag}>"


def btn(cta, slug, where):
    href = cta.get("href") or CAL.format(slug=slug, where=where)
    href = href.replace("{slug}", slug).replace("{where}", where)
    return f'<a class="btn" href="{html.escape(href)}">{t(cta["label"])} {ARROW}</a>'


def row(s, slug, where):
    out = []
    if s.get("cta"):
        out.append(btn(s["cta"], slug, where))
    if s.get("link"):
        out.append(f'<a class="lk" href="{html.escape(s["link"].get("href") or CAL.format(slug=slug, where=where + "-link"))}">{t(s["link"]["label"])}</a>')
    return f'<div class="row">{"".join(out)}</div>' if out else ""


def paras(ps, cls=""):
    return "".join(f'<p{f" class=\"{cls}\"" if cls else ""}>{t(p)}</p>' for p in (ps or []))


def eyebrow(n, label):
    return f'<p class="ey">{f"{n:02d} · " if n else ""}{t(label)}</p>' if label else ""


def table(sec, cmp=False):
    hd = "".join(f'<th{" class=\"r\"" if i == len(sec["head"]) - 1 and sec.get("price_col") else ""}>{t(h)}</th>' for i, h in enumerate(sec["head"]))
    def tr(r):
        rid = ""
        if isinstance(r, dict):
            rid, r = f' id="{r["id"]}"', r["cells"]
        return f"<tr{rid}>" + "".join(f'<td{" class=\"r\"" if i == len(r) - 1 and sec.get("price_col") else ""}>{t(c)}</td>' for i, c in enumerate(r)) + "</tr>"
    body = "".join(tr(r) for r in sec["rows"])
    return f'<div class="tw"><table{" class=\"cmp\"" if cmp else ""}><thead><tr>{hd}</tr></thead><tbody>{body}</tbody></table></div>'


def section(sec, n, slug, i):
    kind, bg = sec["type"], sec.get("bg", "pp")
    hid = f"cst-{slug}-{i}"
    ey = eyebrow(n if sec.get("number", True) else 0, sec.get("eyebrow"))
    h2 = head(sec["h2"], idx=hid) if sec.get("h2") else ""
    lead = f'<p class="lead" style="margin-top:20px">{t(sec["lead"])}</p>' if sec.get("lead") else ""
    top = f"{ey}{h2}{lead}"
    where = sec.get("where", f"s{i}")
    rule = '<div class="w"><hr class="hr" style="margin-bottom:clamp(56px,8vw,112px)"></div>' if sec.get("rule") else ""
    pad = ' style="padding-top:0"' if sec.get("rule") else ""

    if kind == "split":  # statement + text, with an optional photo or card on the right
        right = ""
        if sec.get("photo"):
            right = f'<figure><img src="{sec["photo"]}" alt="{html.escape(sec.get("alt", ""))}" loading="lazy">' + (f'<figcaption class="mono">{t(sec["credit"])}</figcaption>' if sec.get("credit") else "") + "</figure>"
        elif sec.get("card"):
            right = card(sec["card"], slug, where)
        elif sec.get("list"):
            right = f'<ul class="ck">{"".join(f"<li>{t(x)}</li>" for x in sec["list"])}</ul>'
        stmt = f'<p class="stmt" style="margin-top:28px">{t(sec["statement"])}</p>' if sec.get("statement") else ""
        body = f'<div class="prose" style="margin-top:24px">{paras(sec.get("body"))}</div>' if sec.get("body") else ""
        left = f'<div>{top}{stmt}{body}{row(sec, slug, where)}</div>'
        inner = f'<div class="w g2" style="align-items:{sec.get("align", "start")}">{left}<div>{right}</div></div>' if right else f'<div class="w nar">{left}</div>'
    elif kind in ("table", "compare"):
        after = f'<p class="sm mut" style="margin-top:16px">{t(sec["note"])}</p>' if sec.get("note") else ""
        inner = f'<div class="w">{top}{table(sec, kind == "compare")}{after}{row(sec, slug, where)}</div>'
    elif kind == "cards":  # package or feature cards, 2 or 3 across
        cols = sec.get("cols", 3)
        cards = "".join(card(c, slug, f"{where}-{j}") for j, c in enumerate(sec["items"]))
        inner = f'<div class="w">{top}<div class="cards c{cols}">{cards}</div>{row(sec, slug, where)}</div>'
    elif kind == "steps":
        steps = "".join(f'<div class="step"><div class="no">{j + 1:02d}</div><h3>{t(s["h"])}</h3><p>{t(s["p"])}</p></div>' for j, s in enumerate(sec["items"]))
        inner = f'<div class="w">{top}<div style="margin-top:40px">{steps}</div>{row(sec, slug, where)}</div>'
    elif kind == "tiles":  # numbers with labels (results)
        tiles = "".join(
            (f'<div class="tile ph"><img src="{x["photo"]}" alt="{html.escape(x.get("alt", ""))}" loading="lazy"></div>' if x.get("photo") else
             f'<div class="tile"><span class="mono">{t(x.get("k", ""))}</span><div class="n">{t(x["n"])}</div><h3>{t(x["h"])}</h3><p class="mut" style="margin-top:6px">{t(x.get("p", ""))}</p></div>')
            for x in sec["items"])
        cap = f'<p class="mono" style="margin-top:16px">{t(sec["credit"])}</p>' if sec.get("credit") else ""
        inner = f'<div class="w">{top}<div class="tiles">{tiles}</div>{cap}{row(sec, slug, where)}</div>'
    elif kind == "band":  # plum guarantee band
        inner = f'<div class="w"><div class="band pl"><div class="n">{t(sec["n"])}</div><p class="sm">{t(sec["text"])}</p></div></div>'
        return f'<section class="pp band-wrap" style="padding-top:0;padding-bottom:0">{inner}</section>'
    elif kind == "faq":
        qa = "".join(f"<details><summary>{t(q['q'])}</summary><p>{t(q['a'])}</p></details>" for q in sec["items"])
        inner = f'<div class="w g2"><div>{top}</div><div>{qa}</div></div>'
    elif kind == "quotes":
        qs = "".join(f'<div class="q"><span class="m">“</span><div><p>{t(q["q"])}</p><p class="by"><b>{t(q["by"])}</b>, {t(q["role"])}</p></div></div>' for q in sec["items"])
        inner = f'<div class="w">{top}<div class="g2" style="margin-top:48px;grid-template-columns:1fr 1fr">{qs}</div>{row(sec, slug, where)}</div>'
    elif kind == "prose":  # long text: terms, privacy, guides
        blocks = []
        for b in sec["blocks"]:
            if isinstance(b, str):
                blocks.append(f"<p>{t(b)}</p>")
            elif "h3" in b:
                blocks.append(f"<h3>{t(b['h3'])}</h3>")
            elif "list" in b:
                blocks.append(f'<ul class="sq">{"".join(f"<li>{t(x)}</li>" for x in b["list"])}</ul>')
            elif "table" in b:
                blocks.append(table(b["table"]))
        inner = f'<div class="w nar">{top}<div class="prose" style="margin-top:32px">{"".join(blocks)}</div>{row(sec, slug, where)}</div>'
    elif kind == "case":  # a case study: numbers, client, photos, links, and its coverage list kept as is
        kv = "".join(f'<div><div class="n">{t(n)}</div><span class="mono">{t(l)}</span></div>' for l, n in sec["stats"])
        photos = json.loads((ROOT / "pages" / "raw" / f'{sec["photos"]}').read_text()) if sec.get("photos") else []
        strip = ""
        if photos:
            strip = '<div class="strip">' + "".join(f'<img src="{x["src"]}" alt="{html.escape(x["alt"])}" loading="lazy">' for x in photos) + "</div>" + (f'<p class="mono" style="margin-top:10px">{t(sec["credit"])}</p>' if sec.get("credit") else "")
        q = f'<div class="q" style="margin-top:28px"><span class="m">“</span><div><p>{t(sec["quote"])}</p></div></div>' if sec.get("quote") else ""
        links = "".join(f'<a class="lk" href="{html.escape(l["href"])}">{t(l["label"])}</a>' for l in sec.get("links", []))
        press = (ROOT / "pages" / "raw" / sec["press"]).read_text() if sec.get("press") else ""
        body = f'<div class="prose" style="margin-top:20px">{paras(sec.get("body"))}</div>' if sec.get("body") else ""
        head_ = f'<p class="mono" style="color:var(--gold)">{t(sec["tag"])}</p>{head(sec["h2"], idx=hid)}<p class="sm mut" style="margin-top:12px">{t(sec["client"])}</p>'
        left = f'<div>{head_}<div class="kv">{kv}</div><p class="mono" style="margin-top:14px">{t(sec.get("src", ""))}</p>{body}{q}<div class="row">{links}</div></div>'
        inner = f'<div class="w g2">{left}<div>{strip}</div></div>' if strip else f'<div class="w nar">{left}</div>'
        inner += f'<div class="w press-wrap">{press}</div>' if press else ""
    elif kind == "raw":  # forms, embeds and live widgets, kept as they are
        rh = (ROOT / "pages" / "raw" / sec["file"]).read_text() if sec.get("file") else sec["html"]
        wrap = f'<div class="w{" nar" if sec.get("narrow") else ""}">' if True else ""
        inner = f'{wrap}{top}<div class="{sec.get("cls", "raw")}" style="margin-top:32px">{rh}</div></div>'
    elif kind == "close":
        tl = "".join(f'<div><span class="mono">{t(x["k"])}</span>{t(x["p"])}</div>' for x in sec.get("timeline", []))
        inner = f'<div class="w">{ey}{h2}{lead}{row(sec, slug, "close")}' + (f'<div class="tl">{tl}</div>' if tl else "") + "</div>"
        return f'<section class="dk" aria-labelledby="{hid}">{inner}</section>'
    else:
        raise ValueError(f"{slug}: unknown section type {kind}")
    sid = f' id="{sec["id"]}"' if sec.get("id") else ""
    if kind == "case":  # /press reads article.case[id] and .case-h from this page
        return f'<article class="{bg} case"{sid} aria-labelledby="{hid}">{inner.replace(f"<h2 id=\"{hid}\">", f"<h2 class=\"case-h\" id=\"{hid}\">", 1)}</article>'
    return f'<section class="{bg}"{sid}{pad} aria-labelledby="{hid}">{rule}{inner}</section>'


def card(c, slug, where):
    price = f'<div class="price">{t(c["price"])}</div>' if c.get("price") else ""
    unit = f'<p class="sm mut">{t(c["unit"])}</p>' if c.get("unit") else ""
    items = f'<ul class="ck">{"".join(f"<li>{t(x)}</li>" for x in c["list"])}</ul>' if c.get("list") else ""
    p = f'<p style="margin-top:10px">{t(c["p"])}</p>' if c.get("p") else ""
    h = f"<h3>{t(c['h'])}</h3>" if c.get("h") else ""
    go = ""
    if c.get("href"):
        go = f'<a class="lk" href="{html.escape(c["href"])}" style="margin-top:auto;padding-top:18px">{t(c.get("more", "See the package"))}</a>'
    elif c.get("cta"):
        go = btn(c["cta"], slug, where)
    cid = f' id="{c["id"]}"' if c.get("id") else ""
    return f'<div class="card"{cid}><p class="mono" style="color:var(--gold)">{t(c.get("k", ""))}</p>{h}{price}{unit}{p}{items}{go}</div>'


def cover(c, slug):
    photo = c.get("photo")
    bg = f'<div class="bg" role="img" aria-label="{html.escape(c.get("alt", ""))}" style="background-image:url(\'{photo}\')"></div>' if photo else ""
    stats = ""
    if c.get("stats"):
        stats = '<div class="stats">' + "".join(f'<div class="stat"><div class="n">{t(s["n"])}</div><p class="c">{t(s["c"])}</p>' + (f'<span class="mono">{t(s["src"])}</span>' if s.get("src") else "") + "</div>" for s in c["stats"]) + "</div>"
    cap = f'<p class="mono cap">{t(c["credit"])}</p>' if c.get("credit") else ""
    fine = f'<p class="sm mut" style="margin-top:28px;max-width:56ch">{t(c["fine"])}</p>' if c.get("fine") else ""
    aside = f'<aside class="sheet">{c["aside_html"]}</aside>' if c.get("aside_html") else (card(c["card"], slug, "hero-card") if c.get("card") else "")
    if c.get("sheet"):  # run-of-show card: {"label", "title", "items": [[time, line], ...], "note"}
        sh = c["sheet"]
        rows = "".join(f'<li><span>{t(a)}</span>{t(b)}<span></span></li>' for a, b in sh["items"])
        aside = (f'<aside class="sheet" aria-label="{html.escape(sh.get("title", ""))}"><p class="mono" style="color:var(--gold)">{t(sh["label"])}</p>'
                 f'<div class="wk"><b>{t(sh["big"])}</b><span>{t(sh.get("title", ""))}</span></div><ol>{rows}</ol>'
                 + (f'<p class="sm mut" style="margin-top:14px">{t(sh["note"])}</p>' if sh.get("note") else "") + "</aside>")
    left = f'<div>{eyebrow(0, c["eyebrow"])}{head(c["h1"], "h1", f"cst-{slug}-h1")}<p class="lead" style="margin-top:28px">{t(c["lead"])}</p>{row(c, slug, "hero")}{fine}</div>'
    grid = f'<div class="w g2">{left}{aside}</div>' if aside else f'<div class="w">{left}</div>'
    tail = f'<div class="w">{stats}{cap}</div>' if stats or cap else ""
    return f'<section class="dk hero{" photo" if photo else ""}" aria-labelledby="cst-{slug}-h1">{bg}{grid}{tail}</section>'


def build(slug):
    global SLUG
    SLUG = slug
    o = json.loads((ROOT / "pages" / f"{slug}.json").read_text(encoding="utf-8"))
    n, parts = 0, [cover(o["cover"], slug)]
    shared = json.loads((ROOT / "pages" / "_shared.json").read_text(encoding="utf-8"))
    secs = [dict(shared[s["use"]], **{k: v for k, v in s.items() if k != "use"}) if "use" in s else s for s in o.get("sections", [])]
    for i, s in enumerate(secs, 1):
        if s.get("eyebrow") and s.get("number", True) and s["type"] not in ("band", "close", "raw", "case"):
            n += 1
        parts.append(section(s, n, slug, i))
    page = f'<!-- {o.get("page", slug)}: template layout, built by site/restyle/build.py from pages/{slug}.json. Styles: footer block cs-kit-css. -->\n<div class="cst"' + (f' id="{o["root_id"]}"' if o.get("root_id") else "") + '>\n' + "\n".join(parts) + "\n</div>\n" + o.get("after_html", "") + "".join((ROOT / "pages" / "raw" / f).read_text() + "\n" for f in o.get("after_files", []))
    ld = ROOT / "pages" / "raw" / f"{slug}-ld.html"
    if ld.exists():  # the page's structured data for search engines, carried over
        page += ld.read_text() + "\n"
    text = re.sub(r"<[^>]+>", " ", re.sub(r'<section[^>]*class="press[\s\S]*?</section>', "", page))  # outlets' own headlines stay as published
    for b in BANNED:
        assert b not in text, f"{slug}: banned dash {b!r}"
    assert " —" not in page
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / f"{slug}.html").write_text(page, encoding="utf-8")
    return len(page)


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.stem for p in (ROOT / "pages").glob("*.json") if not p.stem.startswith("_"))
    for s in slugs:
        print(s, build(s))
