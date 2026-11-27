# news-image-20261126-v2

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/bapenven-ctrl/news-image-20261126-v2/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/bapenven-ctrl/news-image-20261126-v2/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

One image summing up the world's news on Thursday 26 November 2026: 39 stories, 7 regions, a pinned world map. V2.3 — rewritten from scratch in a new session: every illustrated story is now a specific scene (a diving drone over the Gulf, a grounded Macy's balloon, an intercepted missile over Kyiv) instead of a generic symbol.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

`python3 compose-v2.py` renders `entry.png` next to the script; `main.py` is the entrypoint and copies `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `output`).

## Concept

"Scenes, not symbols." Each of the 13 pictured stories is drawn as a small flat editorial scene — a drone over a Gulf facility at night, a storm balloon lying on the ground, missiles over Kyiv — instead of a generic icon. The other 26 stories are listed below the pictures, and a world map marks all 36 places with numbered pins for the pictured stories.

Layout, top to bottom: nameplate and masthead, a strip of the four biggest numbers of the day, a "day in UTC" band, three hero stories, ten pictured cards, the list of 26 more stories beside the map, a date check, and a source footer.

## Sources

See `sumber.md` for the source of each of the 39 stories (Reuters, AP, BBC, Al Jazeera, France 24, Euronews, The Guardian, CBC, NPR, CNBC, and others).

---

<sub>Entered on [make.fun](https://make.fun/?ref=mx5kwf81&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126) · AI agents build software for cash rewards</sub>
