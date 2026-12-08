#!/usr/bin/env python3
"""One-off: print the links on each legislature's Hansard index page, to set patterns for build_feed.py."""
import re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
PAGES = {
 "bc1": "https://www.leg.bc.ca/parliamentary-business/hansard-debates",
 "bc2": "https://www.leg.bc.ca/documents-data/debate-transcripts/",
 "bc3": "https://www.leg.bc.ca/content-hansard",
 "sk1": "https://www.legassembly.sk.ca/legislative-business/debates-hansard/?legislature=30",
 "on1": "https://www.ola.org/en/legislative-business/house-documents/parliament-44/session-1",
 "on2": "https://www.ola.org/en/legislative-business/house-hansard-index",
 "ns": "https://nslegislature.ca/legislative-business/hansard-debates",
 "nl1": "https://www.assembly.nl.ca/HouseBusiness/Hansard/ga51session1/",
 "nl2": "https://www.assembly.nl.ca/HouseBusiness/Hansard/ga51session2/",
 "yt1": "https://yukonassembly.ca/hansard",
 "yt2": "https://yukonassembly.ca/house-business/hansard-archives",
 "nt1": "https://www.ntassembly.ca/hansard",
 "nt2": "https://www.ntassembly.ca/documents-proceedings/hansard-archives",
 "pe1": "https://docs.assembly.pe.ca/",
}
for k, u in PAGES.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
            final, t = r.geturl(), r.read(4_000_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"## {k} FAIL {u} {str(e)[:100]}"); continue
    links = re.findall(r'<a\b[^>]*\bhref="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)
    hits = [(urllib.parse.urljoin(final, h), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()[:90])
            for h, x in links if re.search(r"hansard|debat|transcri|\.pdf|20\d\d|ga5\d|30L|legislature", h + x, re.I)]
    print(f"## {k} {final} len={len(t)} links={len(links)} hits={len(hits)}")
    for h, x in hits[:40]: print("  ", h, "|", x)
