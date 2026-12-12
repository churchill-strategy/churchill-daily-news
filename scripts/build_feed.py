#!/usr/bin/env python3
"""Build feed/news.json: latest government releases and news coverage for every
jurisdiction churchillstrategy.ca tracks. Stdlib only. Headlines and links are copied
as published; nothing is rewritten. Run by .github/workflows/feed.yml every 10 minutes, and on every push to this file."""
import concurrent.futures as cf, datetime as dt, email.utils, html, json, os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "feed", "news.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36",
      "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.8, */*;q=0.5"}
KEEP = 12
CBC = "https://www.cbc.ca/webfeed/rss/rss-canada-%s"
GLB = "https://globalnews.ca/%s/feed/"
GOV = r"premier|legislat|minister|\bML[AC]s?\b|\bMPPs?\b|\bMNAs?\b|\bMHAs?\b|cabinet|government|\bbill\b|budget|election|\bNDP\b|conservative|liberal|\bparty\b|caucus|throne speech|referendum|by-?election"
CITY = r"council|mayor|city hall|bylaw|municipal|\bcity of\b|city budget|property tax|transit"

def both(*names):  # every regex must match
    return lambda s: all(re.search(n, s, re.I) for n in names)

# code: (name, level, official sources, coverage sources [(outlet, url, filter)])
J = {
 "ca": ("Canada", "federal", [("rss", "https://api.io.canada.ca/io-server/gc/news/en/v2?sort=publishedDate&orderBy=desc&pick=30&format=atom&atomtitle=National%20News")],
        [("CBC News", "https://www.cbc.ca/webfeed/rss/rss-politics", None), ("Global News", GLB % "politics", None)]),
 "ab": ("Alberta", "provincial", [("rss", "https://www.alberta.ca/NewsRoom/newsroom.cfm?format=rss")],
        [("CBC News", CBC % "edmonton", both(GOV)), ("CBC News", CBC % "calgary", both(GOV)), ("Global News", GLB % "edmonton", both(GOV)), ("Global News", GLB % "calgary", both(GOV))]),
 "bc": ("British Columbia", "provincial", [("rss", "https://news.gov.bc.ca/feed")],
        [("CBC News", CBC % "britishcolumbia", both(GOV)), ("Global News", GLB % "bc", both(GOV))]),
 "sk": ("Saskatchewan", "provincial", [("rss", "https://www.saskatchewan.ca/Feeds/NewsFeed.ashx")],
        [("CBC News", CBC % "saskatchewan", both(GOV)), ("CBC News", CBC % "saskatoon", both(GOV)), ("Global News", GLB % "regina", both(GOV)), ("Global News", GLB % "saskatoon", both(GOV))]),
 "mb": ("Manitoba", "provincial", [("rss", "https://news.gov.mb.ca/news/index.rss")],
        [("CBC News", CBC % "manitoba", both(GOV)), ("Global News", GLB % "winnipeg", both(GOV))]),
 "on": ("Ontario", "provincial", [("rss", "https://news.ontario.ca/newsroom/en/rss/allnews.rss")],
        [("CBC News", CBC % "toronto", both(GOV + r"|queen's park", r"ontario|ford|queen's park|provinc")), ("Global News", GLB % "toronto", both(GOV, r"ontario|ford|queen's park|provinc"))]),
 "qc": ("Quebec", "provincial", [("rss", "https://www.quebec.ca/fil-de-presse.rss")],
        [("CBC News", CBC % "montreal", both(GOV + r"|national assembly|\bPQ\b|\bCAQ\b")), ("Global News", GLB % "montreal", both(GOV + r"|national assembly|\bPQ\b|\bCAQ\b"))]),
 "nb": ("New Brunswick", "provincial", [], [("CBC News", CBC % "newbrunswick", both(GOV)), ("Global News", GLB % "new-brunswick", both(GOV))]),
 "ns": ("Nova Scotia", "provincial", [("html", "https://news.novascotia.ca/", r"^/en/20\d\d/\d\d/\d\d/[^/]+$")],
        [("CBC News", CBC % "novascotia", both(GOV)), ("Global News", GLB % "halifax", both(GOV))]),
 "pe": ("Prince Edward Island", "provincial", [], [("CBC News", CBC % "pei", both(GOV))]),
 "nl": ("Newfoundland and Labrador", "provincial", [("rss", "https://www.gov.nl.ca/releases/feed/")], [("CBC News", CBC % "newfoundland", both(GOV))]),
 "yt": ("Yukon", "territorial", [], [("CBC News", CBC % "north", both(GOV, r"yukon|whitehorse"))]),
 "nt": ("Northwest Territories", "territorial", [], [("CBC News", CBC % "north", both(GOV, r"n\.w\.t|northwest territories|yellowknife"))]),
 "nu": ("Nunavut", "territorial", [], [("CBC News", CBC % "north", both(GOV, r"nunavut|iqaluit"))]),
 "toronto": ("Toronto", "municipal", [("rss", "https://www.toronto.ca/news/feed/")],
        [("CBC News", CBC % "toronto", both(CITY, r"toronto|chow|ttc")), ("Global News", GLB % "toronto", both(CITY, r"toronto|chow|ttc"))]),
 "montreal": ("Montreal", "municipal", [], [("CBC News", CBC % "montreal", both(CITY, r"montr[eé]al")), ("Global News", GLB % "montreal", both(CITY, r"montr[eé]al"))]),
 "calgary": ("Calgary", "municipal", [], [("CBC News", CBC % "calgary", both(CITY, r"calgary")), ("Global News", GLB % "calgary", both(CITY, r"calgary"))]),
 "ottawa": ("Ottawa", "municipal", [], [("CBC News", CBC % "ottawa", both(CITY, r"ottawa")), ("Global News", GLB % "ottawa", both(CITY, r"ottawa"))]),
 "edmonton": ("Edmonton", "municipal", [], [("CBC News", CBC % "edmonton", both(CITY, r"edmonton")), ("Global News", GLB % "edmonton", both(CITY, r"edmonton"))]),
 "winnipeg": ("Winnipeg", "municipal", [("rss", "https://www.winnipeg.ca/rss/en/media-releases.xml")],
        [("CBC News", CBC % "manitoba", both(CITY, r"winnipeg")), ("Global News", GLB % "winnipeg", both(CITY, r"winnipeg"))]),
 "mississauga": ("Mississauga", "municipal", [("rss", "https://www.mississauga.ca/?feed=rss2&post_type=news")],
        [("CBC News", CBC % "toronto", both(r"mississauga")), ("Global News", GLB % "toronto", both(r"mississauga"))]),
 "vancouver": ("Vancouver", "municipal", [], [("CBC News", CBC % "britishcolumbia", both(CITY, r"vancouver")), ("Global News", GLB % "bc", both(CITY, r"vancouver"))]),
 "brampton": ("Brampton", "municipal", [], [("CBC News", CBC % "toronto", both(r"brampton")), ("Global News", GLB % "toronto", both(r"brampton"))]),
 "hamilton": ("Hamilton", "municipal", [("rss", "https://www.hamilton.ca/city-council/news-notices/news-releases/rss.xml")],
        [("CBC News", CBC % "hamiltonnews", both(CITY, r"hamilton")), ("Global News", GLB % "hamilton", both(CITY, r"hamilton"))]),
 "quebeccity": ("Quebec City", "municipal", [], [("CBC News", CBC % "montreal", both(CITY, r"quebec city|ville de qu[eé]bec")), ("Global News", GLB % "montreal", both(CITY, r"quebec city|ville de qu[eé]bec"))]),
 "surrey": ("Surrey", "municipal", [("html", "https://www.surrey.ca/news-events/news", r"^/news-events/news/[a-z0-9-]{12,}$")],
        [("CBC News", CBC % "britishcolumbia", both(r"surrey")), ("Global News", GLB % "bc", both(r"surrey"))]),
 "halifax": ("Halifax", "municipal", [], [("CBC News", CBC % "novascotia", both(CITY, r"halifax|\bHRM\b")), ("Global News", GLB % "halifax", both(CITY, r"halifax|\bHRM\b"))]),
 "saskatoon": ("Saskatoon", "municipal", [], [("CBC News", CBC % "saskatoon", both(CITY, r"saskatoon")), ("Global News", GLB % "saskatoon", both(CITY, r"saskatoon"))]),
 "regina": ("Regina", "municipal", [], [("CBC News", CBC % "saskatchewan", both(CITY, r"regina")), ("Global News", GLB % "regina", both(CITY, r"regina"))]),
}

# Hansard (debate transcripts): code -> [(chamber, index page, link regex[, prefix])]. Named groups: d = sitting date
# (YYYYMMDD or YYYY-MM-DD), ybd = date as 26sep18 (Nova Scotia), n = sitting number. With a prefix, the regex is run
# over the raw page (a JSON feed) and the link is prefix + match; otherwise over the page's links. Without a date in
# the link: the House of Commons page title's date for its own sitting, else the first YYYY-MM-DD within 400
# characters after the link (Manitoba), else the date the link was first seen.
# Not covered: ON, YT, NT, PE and NL (their sites refuse GitHub's servers or list no current session).
HANSARD = {
 "ca": [("House of Commons", "https://www.ourcommons.ca/documentviewer/en/house/latest/hansard", r"/documentviewer/en/\d+-\d+/house/sitting-(?P<n>\d+)/hansard$"),
        ("Senate", "https://sencanada.ca/en/in-the-chamber/debates/", r"/en/content/sen/chamber/\d+/debates/(?P<n>\d+)db_(?P<d>\d{4}-\d\d-\d\d)-e$")],
 "ab": [("Legislative Assembly of Alberta", "https://www.assembly.ab.ca/assembly-business/transcripts/transcripts-by-type", r"/hansards/han/legislature_\d+/session_\d+/(?P<d>\d{8})_\d{4}_\d+_han\.pdf$")],
 "bc": [("Legislative Assembly of British Columbia", "https://api.lims.leg.bc.ca/hdms/debates/43rd3rd", r"Debates/43rd\w+/(?P<d>\d{8})(?:am|pm)?-Hansard-n(?P<n>\d+)\.html", "https://www.leg.bc.ca/hansard-content/"),
        ("Legislative Assembly of British Columbia", "https://api.lims.leg.bc.ca/hdms/debates/43rd2nd", r"Debates/43rd\w+/(?P<d>\d{8})(?:am|pm)?-Hansard-n(?P<n>\d+)\.html", "https://www.leg.bc.ca/hansard-content/")],
 "sk": [("Legislative Assembly of Saskatchewan", "https://www.legassembly.sk.ca/api/documents?start=2024-11-01&end=2029-12-31&committee=&type=Debates&sort=committee", r"https://docs\.legassembly\.sk\.ca/legdocs/Assembly/Debates/\w+/(?P<d>\d{8})Debates(?:-AM|-PM)?\.pdf", "")],
 "mb": [("Legislative Assembly of Manitoba", "https://www.gov.mb.ca/legislature/hansard/hansard.html", r"/legislature/hansard/\w+/hansardpdf/(?P<n>\w+)\.pdf$")],
 "qc": [("Assemblée nationale du Québec", "https://www.assnat.qc.ca/en/travaux-parlementaires/journaux-debats.html", r"/assemblee-nationale/\d+-\d+/journal-debats/(?P<d>\d{8})/\d+\.html$")],
 "nb": [("Legislative Assembly of New Brunswick", "https://www.legnb.ca/en/house-business/hansard", r"/hansard/(?P<n>\d+) (?P<d>\d{4}-\d\d-\d\d)\w*\.pdf$")],
 "ns": [("Nova Scotia House of Assembly", "https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1", r"/hansard-debates/assembly-\d+-session-\d+/house_(?P<ybd>\d\d[a-z]{3}\d\d)$")],
 "nu": [("Legislative Assembly of Nunavut", "https://www.assembly.nu.ca/hansard", r"/sites/default/files/\d{4}-\d\d/(?P<d>\d{8})_[^/]*English[^/]*\.pdf$")],
}

def ymd(s):
    s = s.replace("-", "")
    return "%s-%s-%sT00:00:00Z" % (s[:4], s[4:6], s[6:8]) if len(s) == 8 else ""

def parse_hansard(text, base, chamber, pattern, prefix=None):
    """Index page or JSON feed -> [{t, u, d}], one per sitting transcript."""
    if prefix is None: found = [(m.end(), m.group(1)) for m in re.finditer(r'<a\b[^>]*\bhref="([^"#]+)"', text)]
    else: found = [(m.end(), prefix + m.group(0)) for m in re.finditer(pattern, text)]
    title = re.search(r"<title>[^<]*No\. (\d+) - (\w+ \d+, \d{4})", text)
    out, seen = [], set()
    for end, href in found:
        u = urllib.parse.urljoin(base, href.replace("\\", "/")).replace(" ", "%20").split("?")[0] if prefix is None else href
        g = re.search(pattern, urllib.parse.unquote(u))
        if not g or u in seen: continue
        seen.add(u)
        gd, n = g.groupdict(), g.groupdict().get("n")
        d = ymd(gd.get("d") or "")
        if not d and gd.get("ybd"):
            try: d = dt.datetime.strptime(gd["ybd"], "%y%b%d").strftime("%Y-%m-%dT00:00:00Z")
            except ValueError: pass
        if not d and title and n == title.group(1):
            d = dt.datetime.strptime(title.group(2), "%B %d, %Y").strftime("%Y-%m-%dT00:00:00Z")
        if not d and prefix is None:
            near = re.search(r"\d{4}-\d\d-\d\d", text[end:end + 400])
            d = ymd(near.group(0)) if near else ""
        when_ = dt.date.fromisoformat(d[:10]).strftime("%B %-d, %Y") if d else ""
        t = chamber + " Hansard" + (", " + when_ if when_ else "") + (" (sitting " + n + ")" if n and n.isdigit() else "")
        out.append({"t": t, "u": u, "d": d})
    return out

def clean(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s or "", flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", s)))).strip()

def when(s):
    s = (s or "").strip()
    if not s: return ""
    try: d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try: d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError: return ""
    if d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def local(tag): return tag.rsplit("}", 1)[-1].lower()

def parse_feed(text):
    """RSS 2.0 or Atom -> [{t, u, d, x}] (x = text used only for filtering)."""
    root = ET.fromstring(text.encode("utf-8"))
    out = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"): continue
        f = {"title": "", "link": "", "date": "", "desc": ""}
        for c in el:
            n = local(c.tag)
            if n == "title": f["title"] = clean(c.text)
            elif n == "link" and not f["link"]: f["link"] = (c.get("href") or c.text or "").strip()
            elif n in ("pubdate", "published", "updated", "date") and not f["date"]: f["date"] = when(c.text)
            elif n in ("description", "summary") and not f["desc"]: f["desc"] = clean(c.text)[:400]
        if f["title"] and f["link"].startswith("http"):
            out.append({"t": f["title"][:220], "u": f["link"], "d": f["date"], "x": f["title"] + " " + f["desc"]})
    return out

def parse_html(text, base, pattern):
    out, seen = [], set()
    for href, inner in re.findall(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', text, re.S):
        path = href.split("?")[0].split("#")[0]
        title = clean(inner)
        if re.search(pattern, path) and len(title) > 20 and path not in seen:
            seen.add(path)
            out.append({"t": title[:220], "u": urllib.parse.urljoin(base, path), "d": "", "x": title})
    return out

def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            return r.read(3_000_000).decode("utf-8", "replace")
    except Exception as e:  # one dead source must not stop the build
        print("FAIL", url, str(e)[:80], file=sys.stderr)
        return None

def build(pages, old, now):
    """pages: url -> text|None. old: previous news.json. Returns (news, failures)."""
    first_seen = {i["u"]: i["d"] for j in old.get("j", {}).values() for k in ("official", "coverage", "hansard") for i in j.get(k, [])}
    news, fails = {}, []
    for code, (name, level, official, coverage) in J.items():
        prev = old.get("j", {}).get(code, {})
        row = {"name": name, "level": level}
        for kind, sources in (("official", official), ("coverage", coverage)):
            items, ok = [], False
            for src in sources:
                if kind == "official": mode, url, pat, label, flt = src[0], src[1], (src[2] if len(src) > 2 else None), "Government of " + name if level != "municipal" else "City of " + name, None
                else: mode, label, url, flt, pat = "rss", src[0], src[1], src[2], None
                text = pages.get(url)
                if text is None: fails.append(url); continue
                try: got = parse_html(text, url, pat) if mode == "html" else parse_feed(text)
                except ET.ParseError: fails.append(url); continue
                ok = True
                for i in got:
                    if flt and not flt(i["x"]): continue
                    items.append({"t": i["t"], "u": i["u"], "d": i["d"] or first_seen.get(i["u"]) or now, "s": label})
            if sources and not ok: row[kind] = prev.get(kind, [])  # every source down: keep the last good list
            else:
                seen, uniq = set(), []
                for i in sorted(items, key=lambda i: i["d"], reverse=True):
                    key = i["t"].lower()
                    if key not in seen: seen.add(key); uniq.append(i)
                row[kind] = uniq[:KEEP]
        if code in HANSARD:
            items, ok = [], False
            for chamber, url, pat, *pre in HANSARD[code]:
                text = pages.get(url)
                if text is None: fails.append(url); continue
                ok = True
                items += [{"t": i["t"], "u": i["u"], "d": i["d"] or first_seen.get(i["u"]) or now, "s": chamber} for i in parse_hansard(text, url, chamber, pat, *pre)]
            row["hansard"] = sorted(items, key=lambda i: i["d"], reverse=True)[:KEEP] if ok else prev.get("hansard", [])
        row["has_official"] = bool(official)
        news[code] = row
    return news, sorted(set(fails))

ARCHIVE = os.path.join(os.path.dirname(OUT), "..", "archive")

def archive(news, root=ARCHIVE):
    """Append every item not yet archived to archive/YYYY-MM.jsonl (month of its date). Returns count added.
    The feed keeps only the latest KEEP per list; this keeps everything it ever showed."""
    os.makedirs(root, exist_ok=True)
    seen, added = {}, 0
    for code, row in news.items():
        for kind in ("official", "coverage", "hansard"):
            for i in row.get(kind, []):
                path = os.path.join(root, i["d"][:7] + ".jsonl")
                if path not in seen:
                    try: seen[path] = {json.loads(l)["u"] for l in open(path, encoding="utf-8") if l.strip()}
                    except OSError: seen[path] = set()
                if i["u"] in seen[path]: continue
                seen[path].add(i["u"]); added += 1
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"d": i["d"], "j": code, "name": row["name"], "level": row["level"], "kind": kind,
                                        "s": i["s"], "t": i["t"], "u": i["u"]}, ensure_ascii=False) + "\n")
    for f in os.listdir(root):  # a month emptied by a correction is dropped from the list
        if f.endswith(".jsonl") and os.path.getsize(os.path.join(root, f)) == 0: os.remove(os.path.join(root, f))
    months = sorted((f[:-6] for f in os.listdir(root) if f.endswith(".jsonl")), reverse=True)
    json.dump(months, open(os.path.join(root, "index.json"), "w"))  # the archive page reads this to find the files
    return added

def demo():
    assert [c for c, v in J.items() if v[1] == "municipal"] == "toronto montreal calgary ottawa edmonton winnipeg mississauga vancouver brampton hamilton quebeccity surrey halifax saskatoon regina".split()  # the Big Cities tracker, in its order
    rss = '<rss><channel><item><title><![CDATA[Premier &amp; cabinet meet]]></title><link>https://x.ca/a</link><pubDate>Mon, 07 Dec 2026 10:00:00 -0700</pubDate><description>x</description></item><item><title>Storm closes highway</title><link>https://x.ca/b</link><pubDate>Mon, 07 Dec 2026 09:00:00 -0700</pubDate></item></channel></rss>'
    got = parse_feed(rss)
    assert [g["t"] for g in got] == ["Premier & cabinet meet", "Storm closes highway"] and got[0]["d"] == "2026-12-07T17:00:00Z"
    assert both(GOV)(got[0]["x"]) and not both(GOV)(got[1]["x"])
    atom = '<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Statement</title><link href="https://c.ca/s"/><updated>2026-12-07T12:00:00Z</updated></entry></feed>'
    assert parse_feed(atom)[0] == {"t": "Statement", "u": "https://c.ca/s", "d": "2026-12-07T12:00:00Z", "x": "Statement "}
    h = '<a href="/en/2026/12/04/budget-report-released">Budget report released by the province</a><a href="/search/x">Search results for something long</a>'
    assert [i["u"] for i in parse_html(h, "https://news.novascotia.ca/", J["ns"][2][0][2])] == ["https://news.novascotia.ca/en/2026/12/04/budget-report-released"]
    ab = '<a href="https://docs.assembly.ab.ca/LADDAR_files\\docs\\hansards\\han\\legislature_31\\session_2\\20261202_1330_01_han.pdf">PDF</a>'
    assert parse_hansard(ab, "https://www.assembly.ab.ca/", "Legislative Assembly of Alberta", HANSARD["ab"][0][2]) == [{"t": "Legislative Assembly of Alberta Hansard, December 2, 2026", "u": "https://docs.assembly.ab.ca/LADDAR_files/docs/hansards/han/legislature_31/session_2/20261202_1330_01_han.pdf", "d": "2026-12-02T00:00:00Z"}]
    mb = '<a href="/legislature/hansard/43rd_4th/hansardpdf/9.pdf">pdf</a></td><td><a href="x/2026-11-30-chambers.mp4">video</a>'
    assert parse_hansard(mb, "https://www.gov.mb.ca/", "MB", HANSARD["mb"][0][2])[0]["d"] == "2026-11-30T00:00:00Z"
    nb = '<a href="https://www.legnb.ca/content/house_business\\61\\3\\hansard\\08 2026-10-30bil.pdf">x</a>'
    assert parse_hansard(nb, "https://www.legnb.ca/", "NB", HANSARD["nb"][0][2])[0]["t"] == "NB Hansard, October 30, 2026 (sitting 08)"
    bc = '{"redirectLink":"Debates/43rd2nd/20260528pm-Hansard-n188.html"}'
    assert parse_hansard(bc, "", "BC", *HANSARD["bc"][0][2:])[0]["u"] == "https://www.leg.bc.ca/hansard-content/Debates/43rd2nd/20260528pm-Hansard-n188.html"
    ns = '<a href="/legislative-business/hansard-debates/assembly-65-session-1/house_26sep18">2026-Sep-18</a>'
    assert parse_hansard(ns, "https://nslegislature.ca/x", "NS", HANSARD["ns"][0][2]) == [{"t": "NS Hansard, September 18, 2026", "u": "https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1/house_26sep18", "d": "2026-09-18T00:00:00Z"}]
    hoc = '<title>Debates (Hansard) No. 179 - December 5, 2026 (45-1)</title><a href="/documentviewer/en/45-1/house/sitting-179/hansard">x</a>'
    assert parse_hansard(hoc, "https://www.ourcommons.ca/", "HoC", HANSARD["ca"][0][2])[0]["d"] == "2026-12-05T00:00:00Z"
    sk = '"mainUrl":"https://docs.legassembly.sk.ca/legdocs/Assembly/Debates/30L1S/20251022Debates-AM.pdf"'
    assert parse_hansard(sk, "", "SK", *HANSARD["sk"][0][2:])[0]["d"] == "2025-10-22T00:00:00Z"
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        n = {"ab": {"name": "Alberta", "level": "provincial", "official": [{"t": "A", "u": "https://a", "d": "2026-12-07T00:00:00Z", "s": "Government of Alberta"}],
                    "coverage": [{"t": "B", "u": "https://b", "d": "2026-11-30T00:00:00Z", "s": "CBC News"}]}}
        assert archive(n, tmp) == 2 and archive(n, tmp) == 0 and sorted(os.listdir(tmp)) == ["2026-11.jsonl", "2026-12.jsonl", "index.json"] and json.load(open(os.path.join(tmp, "index.json"))) == ["2026-12", "2026-11"]

if __name__ == "__main__":
    demo()
    urls = sorted({s[1] for v in J.values() for s in v[2]} | {s[1] for v in J.values() for s in v[3]} | {h[1] for v in HANSARD.values() for h in v})
    with cf.ThreadPoolExecutor(12) as ex: pages = dict(zip(urls, ex.map(fetch, urls)))
    try: old = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError): old = {}
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    news, fails = build(pages, old, now)
    print("Archived", archive(news), "new items")
    if json.dumps(news, sort_keys=True) == json.dumps(old.get("j"), sort_keys=True):
        print("No change; %d sources failed" % len(fails)); sys.exit(0)
    json.dump({"updated": now, "j": news}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("Wrote", OUT, "| failed sources:", fails or "none")
