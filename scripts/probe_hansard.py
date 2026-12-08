#!/usr/bin/env python3
"""One-off: print the links on each legislature's Hansard index page, to set patterns for build_feed.py."""
import re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
PAGES = {
 "bc-home": "https://www.leg.bc.ca/",
 "bc-a": "https://www.leg.bc.ca/learn/hansard",
 "bc-b": "https://www.leg.bc.ca/hansard",
 "sk-idx": "https://docs.legassembly.sk.ca/legdocs/Legislative%20Assembly/Hansard/Indexes/30/30L-SP-full.html",
 "sk-dir": "https://docs.legassembly.sk.ca/legdocs/Legislative%20Assembly/Hansard/30L2S/",
 "ns-home": "https://nslegislature.ca/",
 "ns": "https://nslegislature.ca/legislative-business/hansard-debates",
 "ab-sit": "https://www.assembly.ab.ca/assembly-business/transcripts/hansard-transcripts/transcripts-by-sitting",
 "mb-3": "https://www.gov.mb.ca/legislature/hansard/43rd_3rd/43rd_3rd.html",
 "mb-idx": "https://www.gov.mb.ca/legislature/hansard/hansard_archive.html",
 "qc-sess": "https://www.assnat.qc.ca/en/travaux-parlementaires/journaux-debats/index-jd/recherche.html",
 "nu-arch": "https://www.assembly.nu.ca/quicktabs/nojs/current_session/2",
 "nl-home": "https://www.assembly.nl.ca/HouseBusiness/",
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
    print(f"## {k} {final} len={len(t)} links={len(links)} hits={len(hits)}")
    for h, x in hits[:40]: print("  ", h, "|", x)
