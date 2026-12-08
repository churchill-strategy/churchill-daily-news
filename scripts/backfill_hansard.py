#!/usr/bin/env python3
"""One-off: put every Hansard of each chamber's current Parliament or Legislature in archive/, with correct dates.
Rewrites the Hansard lines already archived (some were dated the day they were first seen). Run by hand via
.github/workflows/backfill.yml."""
import concurrent.futures as cf, datetime as dt, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from build_feed import HANSARD, J, ARCHIVE, archive, fetch, parse_hansard

EXTRA = {  # earlier sessions and further pages of the current one
 "ca": [("Senate", "https://sencanada.ca/en/in-the-chamber/debates/45-1", HANSARD["ca"][1][2])],
 "ab": [("Legislative Assembly of Alberta", "https://www.assembly.ab.ca/assembly-business/transcripts/transcripts-by-type?legl=31&session=%d" % s, HANSARD["ab"][0][2]) for s in (1, 2)],
 "bc": [("Legislative Assembly of British Columbia", "https://api.lims.leg.bc.ca/hdms/debates/43rd1st", *HANSARD["bc"][0][2:])],
 "nb": [("Legislative Assembly of New Brunswick", "https://www.legnb.ca/en/house-business/hansard/61/%d" % s, HANSARD["nb"][0][2]) for s in (1, 2)],
 "ns": [("Nova Scotia House of Assembly", "https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1?page=%d" % p, HANSARD["ns"][0][2]) for p in range(1, 8)],
}
MB = ["https://www.gov.mb.ca/legislature/hansard/43rd_%s/43rd_%s.html" % (s, s) for s in ("1st", "2nd", "3rd")]

def manitoba(text, base):
    """Calendar page: one table per month ('November 2025'), sittings in day cells with hansardpdf links."""
    out = []
    for month, body in re.findall(r'thead_title">(?:<a[^>]*></a>)?\s*(\w+ \d{4})</strong>(.*?)</table>', text, re.S):
        for day, cell in re.findall(r"<td>\s*(\d{1,2})\s*<br>(.*?)</td>", body, re.S):
            for pdf in re.findall(r'href="(hansardpdf/[\w-]+\.pdf)"', cell):
                d = dt.datetime.strptime("%s %s" % (day, month), "%d %B %Y")
                out.append({"t": "Legislative Assembly of Manitoba Hansard, " + d.strftime("%B %-d, %Y"),
                            "u": base.rsplit("/", 1)[0] + "/" + pdf, "d": d.strftime("%Y-%m-%dT00:00:00Z")})
    return out

def house():
    """Every House of Commons sitting of the current session, dated from each sitting page's title."""
    latest = fetch(HANSARD["ca"][0][1]) or ""
    m = re.search(r"/documentviewer/en/(\d+-\d+)/house/sitting-(\d+)/hansard", latest)
    if not m: return []
    sess, last = m.group(1), int(m.group(2))
    last = max(last, *[int(x) for x in re.findall(r"/house/sitting-(\d+)/hansard", latest)])
    urls = ["https://www.ourcommons.ca/documentviewer/en/%s/house/sitting-%d/hansard" % (sess, n) for n in range(1, last + 1)]
    with cf.ThreadPoolExecutor(6) as ex: pages = list(ex.map(fetch, urls))
    out = []
    for n, (u, t) in enumerate(zip(urls, pages), 1):
        g = re.search(r"<title>[^<]*No\. (\d+) - (\w+ \d+, \d{4})", t or "")
        if not g: print("no date", u); continue
        d = dt.datetime.strptime(g.group(2), "%B %d, %Y")
        out.append({"t": "House of Commons Hansard, %s (sitting %d)" % (d.strftime("%B %-d, %Y"), n), "u": u, "d": d.strftime("%Y-%m-%dT00:00:00Z")})
    return out

def apply(path):
    items = json.load(open(path))
    # Drop the Hansard lines archived so far, so each sitting is stored once, with its real date
    for f in glob.glob(os.path.join(ARCHIVE, "*.jsonl")):
        keep = [l for l in open(f, encoding="utf-8") if l.strip() and json.loads(l).get("kind") != "hansard"]
        open(f, "w", encoding="utf-8").writelines(keep)
    news = {c: {"name": J[c][0], "level": J[c][1], "hansard": v} for c, v in items.items()}
    print("Archived", archive(news), "Hansard transcripts")

if __name__ == "__main__" and sys.argv[2:] == ["apply"]:
    apply(sys.argv[1])
elif __name__ == "__main__":
    items = {c: [] for c in HANSARD}
    for code, srcs in list(HANSARD.items()) + list(EXTRA.items()):
        for chamber, url, pat, *pre in srcs:
            if code == "ca" and chamber == "House of Commons": continue
            text = fetch(url)
            if text is None: continue
            got = parse_hansard(text, url, chamber, pat, *pre)
            print(code, len(got), url)
            items[code] += [dict(i, s=chamber) for i in got if i["d"]]
    for url in MB:
        text = fetch(url)
        got = manitoba(text or "", url); print("mb", len(got), url)
        items["mb"] += [dict(i, s="Legislative Assembly of Manitoba") for i in got]
    got = house(); print("ca house", len(got))
    items["ca"] += [dict(i, s="House of Commons") for i in got]
    json.dump(items, open(sys.argv[1], "w"))  # written to the archive by apply(), on the newest main
