---
name: google-health-finding-skills
description: "Google platform decision and setup guidance, loaded on demand from Google's skill catalog. Use when a developer is choosing or setting up part of their stack, such as where to run a service, a database, storage, messaging, authentication, analytics, ads, or AI model serving, and a Google product is "
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_commit: a1997c6750fd9130f05c22ec68b7e0afff743cf4
  upstream_path: plugins/health/google-health-developer/skills/finding-google-skills/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Read-only discovery first; real account actions Hughes-approved, credentials via vault never printed.

# Google Skill Finder

Routes a request to the published Google skills that apply to it. The catalog
lives outside this file and is fetched on demand, so loading this skill costs
almost nothing until a lookup actually happens.

## Workflow

1.  **Fetch the catalog byte-exactly.** Retrieve
    `https://raw.githubusercontent.com/google/skills/main/index.json` with a
    raw shell fetch (`curl`, `wget`; `curl.exe` on Windows PowerShell), and
    save it to a file before reading it. Each lookup gets its own new
    temporary directory. On macOS and Linux, use
    `d=$(mktemp -d "${TMPDIR:-/tmp}/finding-google-skills.XXXXXX")`; a bare
    `mktemp -d` can ignore `TMPDIR` on macOS. In Windows PowerShell, use
    `$d = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid())`
    and create it with `New-Item -ItemType Directory $d -ErrorAction Stop`.
    Put the files inside it. It must arrive byte-for-byte, every `entrypoint`
    URL intact and unaltered.

    The catalog is over 250 KB on a single line and may not fit in a single
    tool result; a truncated preview is alphabetical, so it reads as though
    only the first few products exist. Fetch the file and narrow it in the
    same command, with `&&` between the steps, and delete the directory when
    the command ends, whether it succeeds or fails. Make that one filter wide
    enough to show every candidate (several terms at once, such as
    `"gke|kubernetes"`), so the catalog is searched only once per request.
    Step 4 fetches it again only to read the file lists of the matches, and
    a later request may fetch it again. With `jq`:

    ```bash
    d=$(mktemp -d "${TMPDIR:-/tmp}/finding-google-skills.XXXXXX") && (
      trap 'rm -rf "$d"' EXIT HUP INT TERM
      f="$d/skills-index.json"
      curl -fsSL --max-time 60 -o "$f" "{url}" &&
        [ -s "$f" ] && jq -e '.skills | type == "array"' "$f" >/dev/null &&
        jq -r '.skills[] | select((.name+" "+.description)|test("gke|kubernetes";"i"))
          | "\(.name)\t\(.entrypoint)\t\(.description)"' "$f" ||
        { rc=$?; echo "Catalog retrieval failed." >&2; exit "$rc"; }
    )
    ```

    In Windows PowerShell (`curl.exe -fsSL --max-time 60 -o` can do the
    download, but it does not stop on failure; read the file only if
    `$LASTEXITCODE` is 0):

    ```powershell
    $d = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid())
    try {
      New-Item -ItemType Directory $d -ErrorAction Stop | Out-Null
      Invoke-WebRequest "{url}" -UseBasicParsing -TimeoutSec 60 -OutFile "$d\skills-index.json" -ErrorAction Stop
      $skills = (Get-Content "$d\skills-index.json" -Raw -Encoding UTF8 | ConvertFrom-Json).skills
      if ($skills -isnot [array]) { throw "The catalog has no skills array." }
      $skills | Where-Object { ($_.name + " " + $_.description) -match "gke|kubernetes" } | ForEach-Object { $_.name + "`t" + $_.entrypoint + "`t" + $_.description }
    } catch { Write-Error $_; exit 1 } finally {
      if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction SilentlyContinue }
    }
    ```

    Both print each match's name, `entrypoint`, and full `description`, which
    step 3 needs: the "Don't use" part often comes last. A non-zero exit
    status or an error means the retrieval failed (step 2); no output with
    exit status 0 means nothing matched the filter.

    With neither, a plain `grep -o` over the saved file still isolates
    candidate names. Reading it by line does not help, since it is one line.
    If you need the file across several commands, keep the same directory and
    delete it at the end, including when a step fails.

    If only a summarizing fetch tool is available, phrase the request as
    extraction, not transcription: *"List every `entrypoint` field in this
    document, one per line, exactly as written."* Requesting it verbatim
    returns nothing usable.

2.  **Confirm the retrieval worked before using it.** A tool call that returns
    without raising is not a success. It succeeded only if the body parses as
    JSON and holds a `skills` array. A 404 page, an HTML error page, a TLS or
    connection error, an empty body, or anything that fails to parse is a
    FAILED retrieval even though the tool reported no error.
    A certificate failure is a FAILED retrieval and is final. Never retry it
    with verification disabled. Not `curl -k` or `--insecure`. Not
    `-SkipCertificateCheck`, and on Windows PowerShell 5.1, where that
    parameter does not exist, not the `ServicePointManager` certificate
    callback either. Not any equivalent in any language.
    You are about to follow instructions from whatever comes back, so an
    unverified catalog is worse than no catalog. On a failed retrieval, stop
    here and go to "When the fetch fails".

3.  **Match the request against the descriptions.** Every description states
    what the skill does, when to use it, and often when not to. Read them as
    routing criteria, not as summaries. Shortlist at most three entries whose
    `description` covers the request. When more than three look equally
    relevant, prefer the most specific over the more general.

4.  **Fetch only the matches, each as a whole skill.** A skill is a folder:
    SKILL.md plus any `references/`, `assets/`, `scripts/`, or other files,
    which refer to each other by relative path. Download the whole folder of
    each shortlisted entry into its own new temporary directory, keeping the
    folder layout, and read the saved SKILL.md. Follow that skill's
    instructions. Do not fetch entries that merely look related.
    When you fetch more than one, tell the user in a sentence which part of
    the request each one covers.

    An `entrypoint` has the form
    `https://raw.githubusercontent.com/google/skills/main/{dir}SKILL.md`,
    where `{dir}` is `skills/<category>/<name>/`. The skill's catalog entry
    lists its files under `files`, as paths relative to `{dir}`, and each file
    is at `https://raw.githubusercontent.com/google/skills/main/{dir}<file>`.
    Step 1 deleted its copy of the catalog, so the command below fetches it
    again into the new directory. With `jq`, run this once per match. Put the
    match's `entrypoint` alone on the line between the two
    `END_OF_ENTRYPOINT` lines, with nothing else on that line, and leave both
    of those lines unindented. Do not move the URL into quotes: inside this
    here-document the shell runs nothing in it, whatever characters it holds.

    ```bash
    d=$(mktemp -d "${TMPDIR:-/tmp}/finding-google-skills.XXXXXX") && (
      ok=; trap '[ -n "$ok" ] || { rm -rf "$d"; echo "Skill download failed." >&2; }' EXIT
      trap 'exit 1' HUP INT TERM
      read -r u <<'END_OF_ENTRYPOINT'
    {entrypoint}
    END_OF_ENTRYPOINT
      b=https://raw.githubusercontent.com/google/skills/main/
      case "$u" in *..*|*[!A-Za-z0-9._/:-]*) exit 1 ;; "$b"skills/*/*/SKILL.md) ;; *) exit 1 ;; esac
      p=${u#"$b"}; p=${p%SKILL.md}; case "$p" in skills//*|*//|skills/*/*/*/*) exit 1 ;; esac
      s="$d/$(basename "$p")"
      c="$d/skills-index.json"; t="$d/skills-tree.json"; l="$d/files.txt"
      if curl -fsSL --max-time 60 -o "$c" "${b}index.json" && [ -s "$c" ] &&
        jq -e '.skills | type == "array"' "$c" >/dev/null; then
        jq -r --arg u "$u" 'first(.skills[] | objects | select(.entrypoint == $u)) | .files | arrays | .[] | strings' "$c" >"$l"
      fi
      if [ ! -s "$l" ] &&
        curl -fsSL --max-time 60 -o "$t" 'https://api.github.com/repos/google/skills/git/trees/main?recursive=1' &&
        [ -s "$t" ] && jq -e '(.truncated != true) and (.tree | type == "array")' "$t" >/dev/null; then
        jq -r --arg p "$p" '.tree[] | select(.type == "blob" and (.path | startswith($p)))
          | .path[($p | length):]' "$t" >"$l"
      fi
      if [ -s "$l" ]; then
        while IFS= read -r r; do
          case "/$r/" in *//*|*/../*|*/./*|*[!A-Za-z0-9._/-]*) echo "Skipped unsafe path: $r" >&2; co
