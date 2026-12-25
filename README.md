# JS13

Four left, four center and four right-leaning news outlets, plus JSSource, the one in between.

Site: https://aarxxyt-ctrl.github.io/js13/

- `news.json`, `editions.json`, `ed/`: JSSource and past editions, written by AI (Claude) four times a day.
- `check.py`: reads the outlets' public feeds about every 10 minutes. It refreshes headlines about once an hour and flags possible major war news. It saves `live.json` on the `live` branch.
- The bar only turns red or black after the reports are confirmed.
