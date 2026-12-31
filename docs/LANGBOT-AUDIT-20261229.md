# LangBot audit (queue 87, 2026-12-29)

Object: langbot-app/LangBot, ~2.7万 stars queue snapshot,
production-grade agentic IM bot platform (Discord/Telegram/
Slack/LINE/QQ/WeChat/WeCom/Lark/DingTalk), bot wired to a
processor (Chat/Agent/Workflow) with per-bot message policy.
Licence verified original LICENSE: Apache-2.0, direct use
allowed with attribution; this batch learned design only, no
code copied, nothing installed/run, no real account. External
sparse clone deleted. Trade is one job, not core.

## Three piles
- Already stronger: approval gate/outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off (theirs on by default), owner sees incoming +
  auto-reply basis, unofficial bridges default off.
- Missing, learned (landed): per-bot message policy
  judgement `channel_value.judged_bot_message_policy/
  bot_message_may_answer` sole authority — group answers
  only on exact-True @mention (false-string ignored), sender
  explicit allowlist, rate budget must remain, sensitive hit
  refuses by name, garbage None never answers. Answering is
  not approval; outbound still gated.
- Not learning: whole platform as second chat authority,
  telemetry default on, plugin market unscreened, hosted
  cloud default, unofficial personal-account bridges.
- Triggers registered: processor wiring judgement, command
  prefix judgement, workflow trigger admission, MCP-server
  exposure judgement — pending real channel wiring.

## Mockery (60 methods, incl. working style)
Method 2: theirs truly answers in ten-plus chat apps today;
Jarvis landed a policy judgement, real WeChat/Telegram
answering still owed. Method 1: install-and-run vs CI red /
real backend not connected / Windows unverified / no formal
package / Release zero — old four all owed. Working style:
main line dispatched queue-next twice and 86 was already
merged by a sibling; judgement bricks pile up (~90 journals)
while real wiring lags. Method 29: answering chat, booking
flights, companionship, trade — same level, none truly wired.

Unverified: CI terminal, full conftest, real channel
wiring, Windows, upstream runtime, Hughes目检.
