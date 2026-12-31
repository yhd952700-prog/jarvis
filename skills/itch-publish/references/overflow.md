d against
  its `--help`; `push --dry-run` was run without credentials.
- **HTML5 upload limits:** at most 1,000 files, 500 MB extracted in total, 200 MB per file,
  240 characters per path; file names are case-sensitive UTF-8. itch.io may raise limits on
  request.
- **Build size:** the backend rejects builds over 30 GB uncompressed.
- **AI disclosure:** projects with generative-AI content must say so in the AI Disclosure
  section; game asset, soundtrack, physical game, comic and book pages without it may be
  delisted. Traditional game AI (pathfinding, procedural generation, dynamic difficulty) needs
  no tag.
- **Most Recent:** a page enters Most Recent only on its first public publish; Draft and
  Restricted pages are not listed.
- Sources: [butler releases](https://github.com/itchio/butler/releases/tag/v15.32.0),
  [Pushing builds](https://itch.io/docs/butler/pushing.html),
  [HTML5 uploads](https://itch.io/docs/creators/html5),
  [quality guidelines](https://itch.io/docs/creators/quality-guidelines),
  [access control](https://itch.io/docs/creators/access-control).
