"""Render out/<slug>.html with kit.css and site-theme.css into PNG previews at 1280 and 375 px."""
import sys, pathlib, asyncio
from playwright.async_api import async_playwright
R = pathlib.Path(__file__).parent
FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,700;1,9..144,400&family=JetBrains+Mono:wght@400;500&display=swap">'
async def main(slugs):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for s in slugs:
            body = (R / "out" / f"{s}.html").read_text()
            doc = f'<!doctype html><html><head><meta name="viewport" content="width=device-width">{FONTS}<style>body{{margin:0}}{(R/"kit.css").read_text()}{(R/"site-theme.css").read_text()}</style></head><body><div id="siteWrapper"><main id="page"><div class="sqs-block sqs-block-code"><div class="sqs-block-content">{body}</div></div></main></div></body></html>'
            f = R / "out" / f"_{s}.html"; f.write_text(doc)
            for w in (1280, 375):
                pg = await b.new_page(viewport={"width": w, "height": 900})
                await pg.goto(f.as_uri()); await pg.wait_for_timeout(1500)
                ov = await pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                await pg.screenshot(path=str(R / "out" / f"{s}-{w}.png"), full_page=True)
                print(s, w, "overflow", ov)
                await pg.close()
        await b.close()
asyncio.run(main(sys.argv[1:]))
