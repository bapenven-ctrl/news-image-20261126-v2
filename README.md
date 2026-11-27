# news-image-20261126 — V2

One image, one day: Thursday 26 November 2026 (UTC). A newspaper page that
tells the whole day in a single picture — 39 stories, 7 regions, every
story dated 26 November 2026.

## Concept

"Scenes, not symbols." Each of the 13 pictured stories is drawn as a small
flat editorial scene — a drone over a Gulf facility at night, a storm
balloon lying on the ground, missiles over Kyiv — instead of a generic
icon. The other 26 stories are listed below the pictures, and a world map
marks all 36 places with numbered pins for the pictured stories.

Layout, top to bottom: nameplate and masthead, a strip of the four
biggest numbers of the day, a "day in UTC" band, three hero stories,
ten pictured cards, the list of 26 more stories beside the map, a date
check, and a source footer.

## Running it

```sh
python3 compose-v2.py   # renders entry.png next to the script
```

`main.py` is the entrypoint: it copies `entry.png` into
`$MAKEFUN_OUTPUT_DIR` (default `output`), creating the directory when
needed.

## Sources

See `sumber.md` for the source of each of the 39 stories (Reuters, AP,
BBC, Al Jazeera, France 24, Euronews, The Guardian, CBC, NPR, CNBC, and
others).
