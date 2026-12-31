ng simple column operations in Excel, a 5-line Python script replaces the entire manual process.
- `csvkit` for quick command-line CSV manipulation without writing code.
- If the output needs to stay in Excel format, use openpyxl.

**Email workflows:**
- macOS: `osascript` can control Mail.app to send emails with attachments.
- Cross-platform: Python `smtplib` for sending, `imaplib` for reading.
- If the email follows a template, generate the body from a template file with variable substitution.

**File management workflows:**
- Shell scripts for move/copy/rename patterns.
- `find` + `xargs` for batch operations.
- `fswatch` or `watchman` for triggered-on-change automation.
- If the user is organizing files into folders by date or type, that's a 3-line shell script.

**Terminal/CLI workflows:**
- Shell aliases for frequently typed commands.
- Shell functions for multi-step sequences.
- Makefiles for project-specific task sets.
- If the user ran the same command with different arguments, that's a loop.

**macOS-specific workflows:**
- AppleScript/JXA for controlling native apps (Mail, Calendar, Finder, Preview, etc.).
- Shortcuts.app for simple multi-app workflows that don't need code.
- `automator` for file-based workflows.
- `launchd` plist files for scheduled tasks (prefer over cron on macOS).

**Cross-application workflows (data moves between apps):**
- Identify the data transfer points. Each transfer is an automation opportunity.
- Clipboard-based transfers in the recording suggest the apps don't talk to each other — look for APIs, file-based handoffs, or direct integrations instead.
- If the user copies from App A and pastes into App B, the automation should read from A's data source and write to B's input format directly.

### Making Proposals Targeted

Apply these principles to every proposal:

1. **Automate the bottleneck first.** The narration and timing in the recording reveal which step is actually painful. A 30-second automation of the worst step beats a 2-hour automation of the whole process.

2. **Match the user's skill level.** If the recording shows someone comfortable in a terminal, propose shell scripts. If it shows someone navigating GUIs, propose something with a simple trigger (double-click a script, run a Shortcut, or type one command).

3. **Estimate real time savings.** Count the recording duration and multiply by how often they do it. "This recording is 4 minutes. You said you do this daily. That's 17 hours per year. Tier 1 cuts it to 30 seconds each time — you get 16 hours back."

4. **Handle the 80% case.** The first version of the automation should cover the common path perfectly. Edge cases can be handled in Tier 3 or flagged for manual intervention.

5. **Preserve human checkpoints.** If the recording shows the user reviewing or approving something mid-process, keep that as a manual step. Don't automate judgment calls.

6. **Propose dry runs.** Every script should have a mode where it shows what it *would* do without doing it. `--dry-run` flags, preview output, or confirmation prompts before destructive actions.

7. **Account for auth and secrets.** If the process involves logging in or using credentials, never hardcode them. Use environment variables, keychain access (macOS `security` command), or prompt for them at runtime.

8. **Consider failure modes.** What happens if the website is down? If the file doesn't exist? If the format changes? Good proposals mention this and handle it.

## Phase 5: Build and Test

When the user picks a tier:

1. Write the complete automation code to a file (suggest a sensible location — the user's project directory if one exists, or `~/Desktop/` otherwise).
2. Walk through a dry run or test with the user watching.
3. If the test works, show how to run it for real.
4. If it fails, diagnose and fix — don't give up after one attempt.

## Cleanup

After analysis is complete (regardless of outcome), clean up extracted frames and audio:

```bash
rm -rf "$WORK_DIR"
```

Tell the user you're cleaning up temporary files so they know nothing is left behind.
