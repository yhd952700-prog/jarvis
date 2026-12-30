# Patrol tldextract real-run 2026-12-29 (takeover23)

- Library: tldextract 5.4.0, BSD-3-Clause (LICENSE original read in
  wheel, Copyright (c) 2013-2026 John Kurkowski).
- Direction check: no direct dependency / no exit before; src zero
  public-suffix splitting. URL authority validation stays url_parse
  (yarl), hostname legality stays idna_host -- no dual authority.
  phonenumbers rejected (phonenumberslite already authority).
- Single exit: `src/common/domain_suffix.py` `domain_parts()`,
  offline bundled PSL snapshot (`suffix_list_urls=()`, never
  network), fail-closed None on bad input.
- Same-batch lock: pyproject direct dep + NOTICE + `uv lock`
  (tldextract v5.4.0, requests-file transitive) + requirements.txt
  regenerated per file-header command, tldextract==5.4.0 in.
- Owed (half-finished, not repaid): daily/workbench entry not
  wired, SBOM regen owed, CI terminal / full conftest / Windows /
  Hughes visual unverified.
