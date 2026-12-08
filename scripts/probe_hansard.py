#!/usr/bin/env python3
"""One-off: print the links on each legislature's Hansard index page, to set patterns for build_feed.py."""
import re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
PAGES = {
 "ca-house": "https://www.ourcommons.ca/documentviewer/en/house/latest/hansard",
 "ca-house-pub": "https://www.ourcommons.ca/PublicationSearch/en/?PubType=37",
 "ca-senate": "https://sencanada.ca/en/in-the-chamber/debates/",
 "ab": "https://www.assembly.ab.ca/assembly-business/transcripts/transcripts-by-type",
 "bc": "https://www.leg.bc.ca/documents-data/debate-transcripts",
 "sk": "https://www.legassembly.sk.ca/legislative-business/debates-hansard/",
 "mb": "https://www.gov.mb.ca/legislature/hansard/hansard.html",
 "on": "https://www.ola.org/en/legislative-business/house-documents",
 "qc": "https://www.assnat.qc.ca/en/travaux-parlementaires/journaux-debats.html",
 "nb": "https://www.legnb.ca/en/house-business/hansard",
 "ns": "https://nslegislature.ca/legislative-business/hansard-debates",
 "pe": "https://www.assembly.pe.ca/legislative-business/house-records/debates",
 "nl": "https://www.assembly.nl.ca/HouseBusiness/Hansard/",
 "yt": "https://yukonassembly.ca/house-business/hansard",
 "nt": "https://www.ntassembly.ca/documents-proceedings/hansard",
 "nu": "https://www.assembly.nu.ca/hansard",
}
for k, u in PAGES.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
            final, t = r.geturl(), r.read(4_000_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"## {k} FAIL {u} {str(e)[:100]}"); continue
    links = re.findall(r'<a\b[^>]*\bhref="([^"#]+)"[^>]*>(.*?)</a>', t, re.S)
    hits = [(urllib.parse.urljoin(final, h), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()[:90])
            for h, x in links if re.search(r"hansard|debat|transcri|han\.pdf|\d{4}-\d\d-\d\d|\d{8}", h + x, re.I)]
    print(f"## {k} {final} len={len(t)} links={len(links)} hits={len(hits)}")
    for h, x in hits[:25]: print("  ", h, "|", x)
