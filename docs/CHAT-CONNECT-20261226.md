# Chat connect 2026-12-26 (Hughes approved 17:37 PST)

Official APIs first. Telegram Bot API (grammY MIT is the registered
framework candidate; current adapter speaks the official Bot API
directly, token filled by Hughes, no account claimed connected).
Slack Bolt (MIT, official) and Discord.js (Apache-2.0) registered
candidates. WhatsApp official Cloud API only; WeChat via enterprise
WeChat official API only; unofficial bridges (Baileys/Wechaty personal
accounts) never enter production (ban risk).

Reply behaviour: external chat replies only by Hughes's rules
(keyword -> exact reply); beyond the rules the message is held for
Hughes and nothing is sent; pausable; every inbound/outbound/hold is
logged visibly (chat_reply_rules.json). Channel enabled flags: only
true True enables ("false" no longer reads enabled).

Social audit (Hughes 17:38 PST, registered, nothing connected, no spend):
- Meta Graph (Facebook/Instagram/Threads): official, app review,
  free tier; adopt when Hughes connects his pages.
- TikTok official API: official, audit required; candidate.
- YouTube googleapis: official client (Apache-2.0), quota; candidate.
- X API: official but paid tiers; Hughes approves spend first.
- LinkedIn / Pinterest / Reddit: official APIs, Reddit free tier
  limited; candidates.
- Bluesky (AT Protocol) / Mastodon: open protocols, MIT/AGPL server;
  client libraries permissive; self-host candidate.
- Xiaohongshu: no official public API; unofficial bridges rejected.

Social order approved by Hughes 17:40 PST: Meta trio -> TikTok ->
YouTube -> LinkedIn/Pinterest/Reddit -> Bluesky/Mastodon -> X (code
ready, no top-up without Hughes spend approval) -> Xiaohongshu last
(browser route). Registry: src/integrations/social_adapters.py;
publish refuses without approval/token, never fakes a post.

All chat tools approved 17:41 PST: official WhatsApp Business/LINE/
Messenger/Instagram DM/Telegram/Slack/Discord/Teams/Google Chat/
DingTalk/Feishu/WeCom/Viber/Kakao/Zalo/QQ code-ready in
src/integrations/chat_adapters.py; self-hosted Matrix/Mattermost/
Rocket.Chat/Zulip registered; unofficial WeChat-personal/
WhatsApp-personal/Signal/iMessage frame-only, default OFF,
risk-labelled, never enabled on a real account by default. Social
registry in social_adapters.py. Unified surface: chat-tools page /
connect-apps social category (UI owner batch). Hughes authorizes
each account himself; nothing claimed connected.
