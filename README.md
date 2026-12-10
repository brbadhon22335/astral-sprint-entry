# Astral Age Sprint: One Minute of Star Magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/brbadhon22335/astral-sprint-entry/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/brbadhon22335/astral-sprint-entry/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

An original ~40-second vertical (720×1280) video of 1980s New Age
space-magic, generated entirely in code — no stock footage, no external
assets. Eight distinct scenes, five seconds each:

1. **The Traveller** — a hooded silhouette with a glowing staff beneath a nebula arch and a rotating sigil.
2. **Chrome Pyramid** — a faceted chrome pyramid floating over a synthwave grid, orbited by chrome octahedra.
3. **Sigil of Dawn** — twin counter-rotating golden and pink sigil rings around a pulsing sun-core.
4. **Crystal Field** — chrome-teal crystal monoliths with rising light beams and floating shards.
5. **Ringed World** — a banded chrome planet with pastel rings and an orbiting moonlet.
6. **The Star Gate** — a swirling violet portal between rune pillars.
7. **Constellation Temple** — a star-map drawing itself above a columned temple with a glowing orb.
8. **Return of Light** — the traveller again, before a rising sun, with birds of light crossing the sky.

The soundtrack is a generated synth-pad chord progression
(Am–F–C–G–Am–F–Dm–E) with soft sparkle arpeggios, synthesised in pure
Python. `video.mp4` is H.264 + AAC at 720×1280, and `keyframes.jpg` is a
4×2 contact sheet (1004×886) of one still from each scene. Every visual —
nebula, chrome geometry, glowing sigils and the hooded traveller — is
drawn programmatically with Pillow in `make_video.py`; nothing is copied
from existing artwork.

## Run

Regenerate the video (requires Python 3, Pillow and ffmpeg):

```sh
python3 make_video.py
```

Produce the entry image (standard library only):

```sh
python3 main.py
```

`main.py` copies `keyframes.jpg` to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`) and prints
the destination path.

## Referral

Join make.fun with referral code `ka6h1nvp`: https://make.fun/r/ka6h1nvp
