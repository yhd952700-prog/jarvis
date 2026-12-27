# Overflow

- re-uploading the same file after a "processing" response, which creates duplicates
- logging in to a platform in a browser session to click Upload on the user's behalf
- reporting a link that was predicted from an id instead of returned by the platform

## Output Format

Return:
- the file check (and any fix applied)
- the per-platform metadata that was approved
- the publishing path used
- one status line per platform with its link

## Quality Gate

Before reporting done:
- every platform got its own caption or title, within its limit
- privacy and disclosures match what the user chose
- the user said yes to this exact version
- each link was read back from the platform, not guessed

## Related Skills

- `video-editing`, `remotion-video-creation`, `manim-video`, `videodb` to produce or fix the video
- `brand-voice` and `content-engine` for the voice of the captions
- `crosspost` for text posts on X, LinkedIn, Threads, and Bluesky
- `social-publisher` for publishing through a SocialClaw workspace
- `x-api` for posting the clip on X
