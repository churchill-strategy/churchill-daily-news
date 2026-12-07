# Churchill Strategy daily news carousels

Slides for the 5:00 a.m. provincial and territorial government briefing, one folder per day and time zone. Public so Instagram, Facebook and Google Drive can fetch them.

## index.json (for churchillstrategy.ca)

`index.json` lists the latest briefing for each province or territory: slide paths, the PDF, headlines and their sources. churchillstrategy.ca reads it to show the briefing on each election tracker page and all of them on /elections.

It rebuilds itself: the "Build briefing index" workflow runs `scripts/build_index.py` on every push to `daily/` and commits the new `index.json`. Keep the folder pattern `daily/YYYY-MM-DD/<region>/` with `captions.md`, `<CODE>-<Name>.pdf` and `<CODE>/NN.jpg`, and keep one `Source:` line per headline, in the same order.

## feed/news.json (live news for churchillstrategy.ca)

`feed/news.json` holds the latest government releases and news coverage for the federal government, every province and territory, and the eight big cities. The "Build news feed" workflow runs `scripts/build_feed.py` every 10 minutes and commits the file when a headline changes. Headlines and links are copied as published; nothing is rewritten. Sources and coverage filters are the `J` table at the top of the script.
