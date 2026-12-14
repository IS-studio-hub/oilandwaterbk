# Oil + Water site build

All pages except the step-scroll home hero are generated.

- `extract.py` — one-off: turns the crawled Squarespace JSON into `data.json` (needs the crawl folder; already run).
- `build.py` — `python3 _build/build.py` rewrites every page (shop, products, blog, info pages…) from `data.json`,
  and refreshes the header, footer and "explore" section of `index.html`.
- Shared styling lives in `assets/site.css`, shared behaviour in `assets/site.js`, photos in `assets/site/` and `assets/img/`.
- To change copy, edit `data.json` (or the template in `build.py`) and re-run the build. Don't hand-edit generated pages.
- Design: the "editorial" edition (white paper, black ink, Noto Serif Display + Libre Franklin, oil-yellow and water-tint accents).
  The home page's step-scroll styles and script are inline in `index.html`; `build.py` only fills its `<!-- build:… -->` blocks.
- `_backup/v1-linen/` keeps the previous linen/olive design (`index.html`, `site.css`, `site.js`, `build.py`). To roll back,
  copy those four files over the current ones and re-run the build.
