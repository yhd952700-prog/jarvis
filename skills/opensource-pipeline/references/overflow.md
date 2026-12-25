# Open-Source Pipeline — Overflow

## Best Practices

- Always run the full pipeline (fork → sanitize → package → re-verify)
  for new releases.
- Keep the staging copy for review until the user decides its fate.
- After any manual fix, fold it into the single commit and re-run the
  sanitizer before publishing.
- Parameterize secrets rather than deleting them — preserve functionality.
