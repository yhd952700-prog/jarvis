```
.well-known/agent-skills/index.json
agent-skills/good-readme/SKILL.md          # single-file  → type: skill-md
agent-skills/pdf-extract.tar.gz            # multi-file   → type: archive
agent-skills/testing-bundle.tar.gz         # bundle convenience archive (not an index entry)
```

### 5. Write the discovery index

Publish a `.well-known/agent-skills/index.json` at your domain root, served as `application/json`. This is the file installers look for: `npx skills add https://yourdomain.com` fetches `https://yourdomain.com/.well-known/agent-skills/index.json`. The source argument must be the bare origin with its scheme — `https://yourdomain.com`, nothing less and nothing more:

- **No scheme** (`yourdomain.com`, `owner/repo`) — the installer treats it as a Git repo to clone, not a site to read an index from.
- **A path** (`https://yourdomain.com/agent-skills`) — the installer looks for an index under that path only; it [no longer falls back](https://github.com/vercel-labs/skills/pull/1990) to the root one.

The document isn't one vendor's format. An open [RFC from Cloudflare](https://github.com/cloudflare/agent-skills-discovery-rfc) extends [RFC 8615](https://www.rfc-editor.org/rfc/rfc8615) — the `.well-known/` convention behind `robots.txt` and `security.txt` — and points at the [agentskills.io discovery schema](https://agentskills.io/):

```json
{
  "$schema": "https://schemas.agentskills.io/discovery/0.2.0/schema.json",
  "skills": [
    {
      "name": "good-readme",
      "description": "One-line 'use this when…' the agent reads to decide relevance.",
      "type": "skill-md",
      "url": "https://yourdomain.com/agent-skills/good-readme/SKILL.md",
      "digest": "sha256:9f2b…"
    },
    {
      "name": "pdf-extract",
      "description": "One-line 'use this when…' for the multi-file skill.",
      "type": "archive",
      "url": "https://yourdomain.com/agent-skills/pdf-extract.tar.gz",
      "digest": "sha256:1c4a…"
    }
  ]
}
```

Exactly two top-level keys, `$schema` and `skills`. Five fields per skill:

- `name` — the slug the installer uses. Must be a valid skill name (lowercase letters, digits, single dashes) or installers reject it, and must be unique across the whole index: installers key on `name`, so a duplicate shadows rather than adds. Fail your build on one.
- `description` — the same one-line trigger the agent reads. Copy it from the skill's own front matter.
- `type` — `skill-md` for a single-file skill (the `url` is the `SKILL.md` itself) or `archive` for a multi-file skill (the `url` is the tarball).
- `url` — where the bytes live. Your domain, per step 3.
- `digest` — `sha256:<hex>` of the exact bytes at `url`. Verification is mandatory rather than optional politeness: a conformant client MUST re-hash what it downloads and MUST NOT use content that fails, so a wrong digest doesn't degrade the install, it blocks it.

A bundle is represented *only* as its member skills, each a normal entry under its own name, plus the combined archive from step 4 that you offer as a download. There's no entry for the bundle as a whole, and no `version`, `origin`, or `bundles` key to add.

### 6. Offer more than one install command


- **`npx skills`** — reads your discovery index: `npx skills add https://yourdomain.com --skill <name> -a <agent> -g`. Omit `--skill` for an interactive pick-list, or pass `--skill '*'` for the whole catalog.
- **`claude plugin`** — Claude's marketplace, and the best path for a bundle (one install pulls the whole set): `claude plugin marketplace add <owner>/<repo>` then `claude plugin install <name>@<marketplace>`. The `<marketplace>` half is the `name` from that repo's `.claude-plugin/marketplace.json`, which needn't match the repo's own name — read it, don't assume it.
- **`gh skill`** — installs one `SKILL.md` from the repo: `gh skill install <owner>/<repo> <name>`. Not available for a bundle slug, which names no single skill directory.
- **`curl`** — dependency-free, and the only method that needs nothing installed first. The command follows the shape from step 4:
  - Single-file: `curl -fsSL --create-dirs https://yourdomain.com/agent-skills/<name>/SKILL.md -o <dir>/<name>/SKILL.md`
  - Multi-file (flat tarball → unpacks into the skill's *own* folder): `mkdir -p <dir>/<name> && curl -fsSL https://yourdomain.com/agent-skills/<name>.tar.gz | tar -xz -C <dir>/<name>`
  - Bundle (each skill is already a folder → unpacks into the skills directory itself): `mkdir -p <dir> && curl -fsSL https://yourdomain.com/agent-skills/<bundle>-bundle.tar.gz | tar -xz -C <dir>`

  The `mkdir -p` isn't optional: `tar -C` fails with "could not chdir" when the target is missing.

Match each method to who copies it: power users want the marketplace, scripts want `curl`, `gh`-native teams want `gh skill`, and a reader following a walkthrough wants one copy-paste line.

### 7. Instrument installs (optional)

You can't see a `curl` that runs on a laptop, but you can measure the parts you serve:

- **Wherever you render install commands** — a docs page, a landing page, a README: which command was copied, which agent, which method, plus copies of the `SKILL.md` body and clicks through to the source repo.
- **Server-side:** hits to `/.well-known/agent-skills/index.json` and each skill `url`, classified by `User-Agent`. Split those buckets before trusting totals — most "agent" traffic to a well-known file is generic bots, not the installers you care about.
- **Per referring page:** when the same install commands appear on more than one page, suffix each event with that page's slug. Otherwise you learn which skills get installed but never which page drove it.

### 8. Verify

- `curl -fsSLI https://yourdomain.com/.well-known/agent-skills/index.json` returns `content-type: application/json`.
- `curl -fsSL` on the same URL returns valid JSON listing every skill you meant to publish, and nothing you didn't.
- For one entry, `curl -fsSL <its url> | sha256sum` matches the `digest` you published. This is the check that quietly fails when you hash something other than what you serve.
- `tar -tzf <name>.tar.gz` lists `SKILL.md` at the archive root, not `<name>/SKILL.md`.
- `npx skills add https://yourdomain.com --skill <name>` installs cleanly into the target agent's skills directory. Then ask the agent something the skill covers and watch whether it loads: that's the only test of whether the `description` earns its trigger.

## Anti-patterns: do NOT do these

- **Pointing the discovery index at `raw.githubusercontent.com`** (or any host you don't build from). The digest and the served bytes drift apart and installs break. Re-host and hash your own copy.
- **Pinning a commit only to avoid the raw-URL problem.** If you re-host correctly, you can safely track the default branch; pinning just makes skills go stale.
- **A wrapping folder inside a single-skill archive.** Installers unpack a flat archive into the skill's directory; a `<name>/<name>/SKILL.md` nesting breaks the install.
- **One discovery entry for a whole bundle.** List each contained skill separately under its own name — installers key on `name`.
- **Inventing index fields the schema doesn't define** — a top-level `version`/`origin` key, a `bundles[]` array, or a per-skill `bundle` field. Anything extra is guesswork an installer won't read.
- **Publishing a digest you can't reproduce.** Split hashing from archiving *and* leave the tarball nondeterministic (unpinned modes, unsorted members, live mtimes, no `gzip -n`) and the hash you advertised stops matching the file you serve, even though the skill didn't change.
- **Skipping the digest.** An index without integrity hashes gives installers nothing to verify; a corrupted or swapped payload installs silently.
- **Passing `npx skills` anything but the bare origin.** A path (`https://yourdomain.com/agent-skills`) scopes the lookup to an index under it with no fallback to the root; a scheme-less `yourdomain.com` is cloned as a Git repo. Pass `https://yourdomain.com`.
- **A single install command.** It's cheap to offer several, and it's the difference between a reader installing or bouncing.

## Final check

1. `.well-known/agent-skills/index.json` exists, is served as `application/json`, is valid JSON, and lists every skill with `name`, `description`, `type`, `url`, `digest`.
2. Every `url` is on a domain you control and build from — no raw repo URLs.
3. Every `digest` matches the bytes actually served at its `url`.
4. Single-file skills are `type: skill-md`; multi-file skills are `type: archive` with a flat tarball; each bundled skill has its own entry, under a name unique across the index.
5. At least `npx skills` plus one repo-based method (`gh skill` or the Claude plugin marketplace) install cleanly.
