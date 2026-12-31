### Help the user install it

1. Check whether it is there: `kane-cli --version`. If a version prints, go to step 4.
2. Tell the user Kane CLI is not installed and ask before installing. Then run one of:

```bash
npm install -g @testmuai/kane-cli        # Node 18 or later
brew install LambdaTest/kane/kane-cli    # macOS or Linux, no Node needed
```

   Web runs need Google Chrome on the machine.
3. Sign in. `kane-cli login` is interactive, so ask the user to run it in their terminal. In CI, use `kane-cli login --username "$LT_USERNAME" --access-key "$LT_ACCESS_KEY"`.
4. Confirm the setup with `kane-cli whoami`.
5. Install the Kane CLI skill so you have the full command set:

```bash
npx agentskillsforall add https://github.com/LambdaTest/agent-skills.git --skill kanecli-skill
```

If the user declines, continue with the task and state in your report that browser verification was skipped.

### Kane CLI skill file

Read the Kane CLI skill before you use anything beyond `kane-cli run`:

- Kane CLI skill file: https://github.com/LambdaTest/agent-skills/blob/main/kanecli-skill/SKILL.md
- Agent guide: https://testmuai.com/kane-cli/agents.md
- Kane CLI repository and docs: https://github.com/LambdaTest/kane-cli
