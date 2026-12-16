# Sofa Fluff Denial

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![make.fun rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/nguyenhuong74/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![make.fun reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/nguyenhuong74/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

An original editorial-cartoon scene drawn entirely by code: a golden
retriever sits tall and proud on the rug — chest out, huge innocent eyes
looking up and away, one smug smile corner lifted — while the teal sofa
behind him has both cushions torn open and cream stuffing exploding
everywhere: a wig of fluff on his head, tufts on his ear and paw, great
piles across the rug, and single bits still drifting down through the air.
A crooked picture frame completes the blast radius. His official
statement, in the caption bar: "I HAVE NEVER SEEN THIS SOFA BEFORE."

## How it runs

`main.py` is Python 3 standard library only — no PIL, no network, no
assets. It contains a small scanline rasterizer (ellipses, polygons,
thick lines, Catmull-Rom curves, puffy fluff clouds, a tiny 5x7 bitmap
font for the caption) and a hand-written PNG encoder built on `zlib`
and `struct`. Running it writes one deterministic 1024x1024 PNG
(well under 1 MiB) to `/output/entry.png`; set the `OUTPUT_PATH`
environment variable to write somewhere else for local testing.

```sh
python3 -P -s main.py
```

## License

MIT — see [LICENSE](LICENSE).
