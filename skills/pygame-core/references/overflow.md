Loop and movement tested on 2026-12-14.

- pygame-ce 2.5.8 (released 2026-08-09) is the latest release; it needs Python 3.10+ and
  ships wheels for CPython 3.10 to 3.15 and PyPy 3.11. It bundles SDL 2.32.10.
- Legacy pygame's latest release is 2.6.1 (2024-09-29). Its wheels stop at CPython 3.13, so
  on Python 3.14 and newer `pip install pygame` falls back to building the source archive.
- The standalone example uses pygame-ce 2.5.8. Tests cover movement, invalid frame counts
  and a PNG captured with SDL dummy drivers.
- Sources: [pygame-ce on PyPI](https://pypi.org/project/pygame-ce/),
  [pygame-ce releases](https://github.com/pygame-community/pygame-ce/releases),
  [pygame-ce docs](https://pyga.me/docs/), [pygame on PyPI](https://pypi.org/project/pygame/).
