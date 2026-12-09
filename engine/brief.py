"""5:00 a.m. provincial and territorial briefing carousels (Churchill Strategy brand).

  python3 brief.py stories.json        -> out/<date>/<CODE>/NN.png (1080x1350), out/<date>/<CODE>.pdf,
                                          out/<date>/captions.md, out/<date>/contact-sheet.png, out/<date>/briefing-<date>.zip

stories.json: {"date": "2026-10-27", "AB": [story, ...], "NT": [...]} -> renders only the codes present (empty list = quiet morning)
story: {"level", "place", "headline", "summary", "date", "breaking", "source", "url"}
Max 10 slides per carousel: cover + up to 8 stories + close. Missing or empty code -> "quiet morning" carousel.
Brand: Fraunces 800 headlines, Archivo text, white canvas, Bone blocks, Brass only for the check and rules,
Aubergine once per carousel (the close). Never party colours.
"""
import html, json, pathlib, sys, zipfile, datetime as dt

HERE = pathlib.Path(__file__).parent
NAMES = {"BC": "British Columbia", "AB": "Alberta", "SK": "Saskatchewan", "MB": "Manitoba", "ON": "Ontario",
         "QC": "Quebec", "NB": "New Brunswick", "NS": "Nova Scotia", "PE": "Prince Edward Island",
         "NL": "Newfoundland and Labrador", "YT": "Yukon", "NT": "Northwest Territories", "NU": "Nunavut"}
ORDER = list(NAMES)
MAX_STORIES = 8
GEO = json.loads((HERE / "geo" / "provinces.json").read_text())
e = html.escape

CSS = """<style>
@font-face{font-family:"Fraunces";src:url("fonts/Fraunces.ttf");font-weight:100 900}
@font-face{font-family:"Archivo";src:url("fonts/Archivo.ttf");font-weight:100 900}
:root{--ink:#15171C;--muted:#5E594F;--bone:#F3EFE7;--brass:#B08D57;--brass-deep:#7A5F35;--hair:#E6E6E6;--aub:#3D2A4E}
*{box-sizing:border-box;margin:0}
html,body{width:1080px;height:1350px;overflow:hidden;background:#fff}
body{font:400 30px/1.4 "Archivo",Arial,sans-serif;color:var(--ink);padding:76px 84px 60px;display:flex;flex-direction:column;gap:38px}
.hd{display:flex;align-items:center;gap:18px}.hd img{width:54px;height:54px}
.eyebrow{font-weight:600;font-size:23px;letter-spacing:.08em;text-transform:uppercase;color:var(--brass-deep)}
.pg{margin-left:auto;font-weight:600;font-size:22px;color:var(--muted);font-variant-numeric:tabular-nums}
.flag{background:var(--ink);color:#fff;font-weight:600;font-size:22px;letter-spacing:.12em;text-transform:uppercase;padding:11px 16px 10px;border-radius:8px}
h1{font:800 80px/1.04 "Fraunces",Georgia,serif;letter-spacing:-.015em;text-wrap:balance}
h1.cover{font-size:84px}
.block{background:var(--bone);border-radius:28px;padding:42px 48px;display:flex;flex-direction:column;gap:22px}
.lead{font-size:38px;line-height:1.36;max-width:30ch}
.meta{font-weight:600;font-size:22px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.map{background:var(--bone);border-radius:28px;padding:20px;display:flex;justify-content:center}
.map svg{width:100%;height:400px}
.tally{display:flex;gap:16px;flex-wrap:wrap}
.tally span{border:2px solid var(--ink);border-radius:999px;padding:9px 20px 8px;font-weight:600;font-size:22px;letter-spacing:.06em;text-transform:uppercase}
.tally b{font:800 26px/1 "Fraunces",Georgia,serif;margin-right:8px}
.grow{flex:1}
.main{flex:1;display:flex;flex-direction:column;justify-content:center;gap:40px;min-height:0}
h1.story{font-size:88px}
.lead.big{font-size:42px}
.foot{border-top:3px solid var(--brass);padding-top:24px;display:flex;justify-content:space-between;align-items:flex-end;gap:30px}
.src{font-size:21px;line-height:1.35;color:var(--muted);max-width:620px}
.foot img{height:60px}
body.dark{background:var(--aub);color:#fff}
body.dark .eyebrow{color:var(--brass)}body.dark .pg,body.dark .src{color:#D9D3C7}body.dark h1{color:#fff}
body.dark .foot{border-top-color:var(--brass)}
.btn{align-self:flex-start;background:#fff;color:var(--ink);font-weight:600;font-size:30px;padding:20px 38px;border-radius:50px}
.quiet{font-size:34px;line-height:1.4;max-width:30ch}
</style>"""


def page(body, dark=False):
    return f'<!doctype html><html><head><meta charset="utf-8">{CSS}</head><body class="{"dark" if dark else ""}">{body}</body></html>'


def head(eyebrow, n, total, breaking=False, mark="mark-dark.svg"):
    left = '<span class="flag">Breaking</span>' if breaking else f'<img src="brand/{mark}" alt="">'
    return f'<div class="hd">{left}<span class="eyebrow">{e(eyebrow)}</span><span class="pg">{n}/{total}</span></div>'


def foot(src, logo="lockup-dark.svg", grow=True):
    return ('<div class="grow"></div>' if grow else "") + f'<div class="foot"><p class="src">{src}</p><img src="brand/{logo}" alt="Churchill Strategy"></div>'


def map_svg(code):
    others = "".join(f'<path d="{d}" fill="#D9D3C7" stroke="#F3EFE7" stroke-width="2"/>' for c, d in GEO["p"].items() if c != code)
    return (f'<svg viewBox="0 0 {GEO["w"]} {GEO["h"]}" preserveAspectRatio="xMidYMid meet">{others}'
            f'<path d="{GEO["p"][code]}" fill="#15171C" stroke="#F3EFE7" stroke-width="2"/></svg>')


def slides(code, stories, day):
    name, stories = NAMES[code], stories[:MAX_STORIES]
    total = len(stories) + 2 if stories else 3
    longday = day.strftime("%A, %B %-d, %Y")
    kind = "territory" if code in ("YT", "NT", "NU") else "province"
    out = []
    counts = {}
    for s in stories:
        counts[s["level"]] = counts.get(s["level"], 0) + 1
    tally = "".join(f'<span><b>{v}</b>{e(k)}</span>' for k, v in counts.items())
    nb = sum(1 for s in stories if s.get("breaking"))
    lede = (f"{len(stories)} government {'story' if len(stories) == 1 else 'stories'} since yesterday"
            + (f", {nb} breaking." if nb else ".")) if stories else "No new government stories overnight."
    out.append(page(head("5:00 a.m. briefing", 1, total) + f'<h1 class="cover">{e(name)} this morning.</h1>'
                    f'<div class="map">{map_svg(code)}</div><p class="lead">{e(lede)}</p>'
                    + (f'<div class="tally">{tally}</div>' if tally else "")
                    + foot(f"{e(longday)}. Swipe for the stories.")))
    if not stories:
        out.append(page(head(name, 2, total) + '<h1>A quiet morning.</h1>'
                        f'<div class="block"><p class="quiet">We found no new provincial, municipal, federal or Indigenous government news for this {kind} in the last 24 hours. We will check again tomorrow at 5:00 a.m.</p></div>'
                        + foot("Public sources only.")))
    for i, s in enumerate(stories, 2):
        place = s.get("place") or ""
        eyebrow = s["level"] + ("" if not place or place.lower().endswith("-wide") else f" · {place}")
        out.append(page(head(eyebrow, i, total, s.get("breaking"))
                        + f'<div class="main"><h1 class="story">{e(s["headline"])}</h1><div class="block"><p class="lead big">{e(s["summary"])}</p>'
                        f'<p class="meta">{e(s["date"])}</p></div></div>'
                        + foot(f'Source: {e(s["source"])}.', grow=False)))
    out.append(page(head("Churchill Strategy", total, total, mark="mark-rev.svg")
                    + f'<div class="main"><h1 class="story">That was {e(name)} at 5:00 a.m.</h1>'
                    '<p class="quiet">Events that fill. Campaigns that win. We plan conferences, AGMs and campaign announcements across Canada.</p>'
                    '<span class="btn">Book a 20-minute call</span></div>'
                    + foot("Public sources only. Reported the same way for every party. churchillstrategy.ca", "lockup-rev.svg", grow=False), dark=True))
    return out


def caption(code, stories, day):
    name = NAMES[code]
    lines = [f"{name}, {day.strftime('%B %-d')}: your 5:00 a.m. government briefing."]
    for s in stories[:MAX_STORIES]:
        lines.append(f"{'BREAKING: ' if s.get('breaking') else ''}{s['headline']} ({s['level']})")
    if not stories:
        lines.append("A quiet morning: no new government stories overnight.")
    lines.append("Public sources only. Book a 20-minute call at churchillstrategy.ca")
    lines.append("")
    lines += [f"Source: {s['source']}, {s['url']}" for s in stories[:MAX_STORIES]]
    return "\n".join(lines)


def render(data):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    day = dt.date.fromisoformat(data["date"])
    od = HERE / "out" / data["date"]; od.mkdir(parents=True, exist_ok=True)
    caps, thumbs, problems = [], [], []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for code in [c for c in ORDER if c in data]:  # only the jurisdictions in this run (one time zone)
            stories = data.get(code) or []
            cd = od / code; cd.mkdir(exist_ok=True)
            for f in cd.glob("*.png"): f.unlink()
            paths = []
            for i, doc in enumerate(slides(code, stories, day), 1):
                f = HERE / "_slide.html"; f.write_text(doc)
                pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready")
                if pg.evaluate("document.querySelector('.foot').getBoundingClientRect().bottom > 1350 - 30"):
                    problems.append(f"{code}/{i:02d} overflows")
                path = cd / f"{i:02d}.png"; pg.screenshot(path=str(path)); paths.append(path)
            ims = [Image.open(x).convert("RGB") for x in paths]
            for x, im in zip(paths, ims): im.save(x.with_suffix(".jpg"), quality=92)  # Instagram needs JPEG
            ims[0].save(od / f"{code}-{NAMES[code].replace(' ', '-')}.pdf", save_all=True, append_images=ims[1:], resolution=144)
            thumbs.append(ims)
            caps.append(f"## {NAMES[code]} ({len(paths)} slides)\n\n{caption(code, stories, day)}\n")
        b.close()
    (od / "captions.md").write_text(f"# 5:00 a.m. briefing captions, {day:%B %-d, %Y}\n\n" + "\n".join(caps))
    # contact sheet: one row per jurisdiction
    tw, th = 216, 270
    sheet = Image.new("RGB", (tw * 10 + 22, th * len(thumbs) + 2 * len(thumbs)), "#E6E6E6")
    for r, ims in enumerate(thumbs):
        for c, im in enumerate(ims):
            sheet.paste(im.resize((tw, th)), (c * (tw + 2), r * (th + 2)))
    sheet.save(od / "contact-sheet.png")
    with zipfile.ZipFile(od / f"briefing-{data['date']}-{'-'.join(c for c in ORDER if c in data)}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(od.rglob("*")):
            if f.suffix in (".png", ".pdf", ".md") and f.name != "contact-sheet.png":
                z.write(f, f.relative_to(od))
    (HERE / "_slide.html").unlink(missing_ok=True)
    print("\n".join(problems) or "no overflow")
    return od


if __name__ == "__main__":
    assert len(slides("AB", [{"level": "Provincial", "place": "Edmonton", "headline": "h", "summary": "s", "date": "d", "source": "x", "url": "u"}] * 12, dt.date(2026, 10, 27))) == 10
    assert len(slides("NU", [], dt.date(2026, 10, 27))) == 3
    print(render(json.loads(pathlib.Path(sys.argv[1]).read_text())))
