# JS13

Four left, four center and four right-leaning news outlets, plus JSSource, the one in between.

Site: https://aarxxyt-ctrl.github.io/js13/

- `news.json`, `editions.json`, `ed/`: JSSource and past editions, written by AI (Claude) four times a day.
- `check.py`: reads the outlets' public feeds about every 10 minutes. It refreshes headlines about once an hour and flags possible major war news. It saves `live.json` on the `live` branch.
- The bar only turns red or black after the reports are confirmed.
- `local.py`, `feeds.json`: local outlets for countries and US states, about every two hours, saved on the `world` branch.
- `translate.py`: machine translation (MADLAD-400 3B, Apache 2.0) into the other languages.
- `assets.py`: NASA pictures and World Bank facts for the globe.

Credits: globe pictures from NASA GIBS and Worldview. Country facts from the World Bank (CC BY 4.0) and world-countries (ODbL). Borders from Natural Earth. Flags from flag-icons (MIT). Front line from DeepState. Earthquakes from USGS, storms from NASA EONET. Location guess from GeoJS. Fonts: Barlow (OFL).

After changing `app.js` or `index.html`, run `python3 stamp.py` before pushing. Open tabs then refresh themselves.
