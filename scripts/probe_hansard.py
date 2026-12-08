#!/usr/bin/env python3
"""One-off: print the links on each legislature's Hansard index page, to set patterns for build_feed.py."""
import re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
PAGES = {
 "bc": "https://www.leg.bc.ca/parliamentary-business/overview/43rd-parliament/2nd-session/debate-transcripts",
 "bc1": "https://www.leg.bc.ca/parliamentary-business/overview/43rd-parliament/1st-session/debate-transcripts",
 "ns": "https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1",
 "sk": "https://www.legassembly.sk.ca/legislative-business/debates-hansard/",
 "mb3": "https://www.gov.mb.ca/legislature/hansard/43rd_3rd/43rd_3rd.html",
 "sen": "https://sencanada.ca/en/in-the-chamber/debates/45-1",
 "nb2": "https://www.legnb.ca/en/house-business/hansard/61/2",
 "hoc1": "https://www.ourcommons.ca/documentviewer/en/45-1/house/sitting-1/hansard",
 "ab": "https://www.assembly.ab.ca/assembly-business/transcripts/transcripts-by-type?legl=31&session=1",
}
for k, u in PAGES.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
            final, t = r.geturl(), r.read(4_000_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"## {k} FAIL {u} {str(e)[:100]}"); continue
    links = re.findall(r'<a\b[^>]*\bhref="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)
    hits = [(urllib.parse.urljoin(final, h), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()[:90])
            for h, x in links if re.search(r"hansard|debat|transcri|\.pdf|20\d\d|ga5\d|30L|legislature", h + x, re.I)]
    if k=="sk": print("SKLINKS", [h for h,x in links if re.search(r"hansard|legdocs|debat",h,re.I)][:60])
    if k=="hoc1": print("HOCDATE", re.findall(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), \w+ \d+, \d{4}", t)[:3], re.findall(r"<title>(.*?)</title>", t, re.S)[:1])
    print(f"## {k} {final} len={len(t)} links={len(links)} hits={len(hits)}")
    for h, x in hits[-30:]: print("  ", h, "|", x)
