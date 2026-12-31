al`
builds, BuildOutput inside ContentRoot, misspelled keys. Read the per-depot count and size: a
depot far smaller than the build folder usually means a wrong mapping. It never logs in or
uploads; `--help` lists every check.

### 3. Upload the build

```bat
REM Windows, from the SDK root. Use the build account, not an admin login.
tools\ContentBuilder\builder\steamcmd.exe ^
  +login <build_account> ^
  +run_app_build ..\scripts\app_build_1000.vdf ^
  +quit
```

On Linux and macOS use `builder_linux/steamcmd.sh` or `builder_osx/steamcmd.sh` (reference,
section 2). The first login is interactive: the user types the password and Steam Guard code
at steamcmd's prompts. Keep passwords out of command-line arguments, where shell history,
process lists and CI logs expose them. Later and CI runs reuse the saved login token
(reference, section 4).

## Verify

Run these yourself and report the result:

1. `python scripts/check_steam_build.py <app_build.vdf> --strict` exits 0, and each depot's file
   count and size match the build folder.
2. The `Preview` run's console ends with `Successfully finished AppID <id> build preview`, and
   the manifest in `BuildOutput` lists the expected files. On the real upload, the same line
   must report a BuildID instead of `preview`; if it still says `preview`, `Preview` is still
   `1` and nothing was uploaded.
3. On failure, read the `*.log` files in `BuildOutput`, not just the console, and match the
   error to the troubleshooting table in the reference.
4. Ask the user to confirm the BuildID appears on the Builds page, is live on the intended
   branch, and launches from that branch on every listed OS.

## Gotchas

- **`default` cannot be set live from a script.** `SetLive` works only for beta branches; the
  customer build is promoted by hand on the Builds page.
- **Store page before build.** The build cannot be submitted for review until store presence
  is submitted, and both must pass.
- **Coming Soon clock never started.** An approved page stays hidden until someone clicks
  **Post as Coming Soon**; the minimum period counts only public days.
- **Approved titles never auto-release.** A person clicks **Release App** at the chosen time.
- **Generative AI left out of the Content Survey.** Content made with AI that ships to players
  (art, audio, text, localization) is *pre-generated*; content made while the game runs is
  *live-generated* and also needs a description of the guardrails against illegal output. AI
  tools used only to work faster need no entry. Some answers cannot be edited after approval
  without Steam Support.
- **Build rejected for missing features.** Every feature ticked on the store's Basic Info tab
  and every listed OS must work in the reviewed build; untick features that are not done.
- **Mac or Linux installs no files.** The OS depots are not in the package. Add every depot on
  *Associated Packages & DLC*.
- **"Failed to get application info".** Wrong App ID, the account does not own the app, or the
  App Admin config was never **Published**.
- **`status = 6` on build.** The build account lacks permission for the App ID, or
  `ContentRoot`/`LocalPath` points at an empty or wrong folder.
- **macOS game launches as Intel on Apple Silicon.** A launch option pointing at
  `Game.app/Contents/MacOS/Game` runs with the Steam client's architecture; pointing at
  `Game.app` lets macOS pick the best architecture in the bundle.
- **Security change right before launch.** Changing the build account's email or phone blocks
  it from setting builds live on a released app for a few days (Version notes).
- **Private beta leaked.** Set the branch password before setting a build live on it; a branch
  without one is visible to every owner under *Game Versions & Betas*.
- **"Unknown" on Steam Deck or Steam Machine.** Hardware compatibility is a separate review that
  needs a finished build review and never blocks release. Checklist in the reference.
- **Committed login token.** `config.vdf` and the account password are secrets. A leaked token
  means re-securing the account.

## References

- Read `references/steampipe-build-scripts.md` when the app has several depots or platforms,
  needs `FileExclusion`/`FileProperties`, uses beta branches, uploads from CI, targets Steam
  Deck Verified, or a build fails.
- `scripts/check_steam_build.py`: run before every upload (Pattern 2); `--help` for all checks.

## Related skills

- `itch-publish`: the same game on itch.io with butler, often shipped alongside Steam.
- `game-jam` / `prototype-fast`: earlier stages of the same project.

## Version notes

Last verified: 2026-11-30. Steam changes these; recheck the linked pages before quoting them.

- **Steam Direct fee:** USD 100 (or local equivalent) per app, not refundable, recouped after
  the product reaches USD 1,000 Adjusted Gross Revenue, payable by any Steam payment method
  except Steam Wallet funds.
- **Tax verification:** Valve's pages give 2 to 7 business days (Onboarding FAQ) and up to 30
  days (Onboarding), with possible requests for more documents; tax details are locked while it
  runs.
- **First few titles:** 21 days between paying the app fee and releasing that game.
- **Coming Soon:** a new product must be public as Coming Soon for at least 2 weeks before
  release.
- **Reviews:** the store presence review typically takes 3 to 5 business days (Release
  Process; Onboarding says 1 to 5 days for store page and build review); Valve asks for at
  least 7 business days before the date you need.
- **Build account security change:** 3-day wait before it can set a build live on a released
  app. Setting live on a released app is confirmed by Steam Mobile Authenticator or SMS.
- **Steam Deck / Steam Machine review:** results publish automatically after about a week
  unless a fixing build is uploaded first.
- **macOS launch:** the Steam client process is x86_64, so direct binary launches run as
  x86_64 on Apple Silicon.
- Sources: [Steam Direct Fee](https://partner.steamgames.com/doc/gettingstarted/appfee),
  [Onboarding](https://partner.steamgames.com/doc/gettingstarted/onboarding),
  [Onboarding FAQ](https://partner.steamgames.com/doc/gettingstarted/faq),
  [Coming Soon](https://partner.steamgames.com/doc/store/coming_soon),
  [Review Process](https://partner.steamgames.com/doc/store/review_process),
  [Release Process](https://partner.steamgames.com/doc/store/releasing),
  [Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey),
  [Uploading to Steam](https://partner.steamgames.com/doc/sdk/uploading),
  [Branches](https://partner.steamgames.com/doc/store/application/branches),
  [Steam Deck and Steam Machine Compatibility Review](https://partner.steamgames.com/doc/steamhardware/compat).
