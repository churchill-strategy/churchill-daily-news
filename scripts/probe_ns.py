import re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
t = urllib.request.urlopen(urllib.request.Request("https://nslegislature.ca/legislative-business/hansard-debates/assembly-65-session-1", headers=UA), timeout=120).read().decode("utf-8", "replace")
for m in list(re.finditer(r"/proceedings/hansard/65-1/h\w+\.pdf", t))[:3]:
    print("CTX", re.sub(r"\s+", " ", t[m.start() - 900:m.end() + 200]))
