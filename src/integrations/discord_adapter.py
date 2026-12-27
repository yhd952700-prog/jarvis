"""
Discord Integration Adapter for Jarvis AI OS.

Provides integration with Discord for sending/receiving messages,
embeds and rich content, slash commands, server/user management,
and webhook support.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    credential_safe_urlopen,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.channel_value import (
    channel_id_or_none, channel_limit, channel_text_or_none,
    clean_embed_dict, clean_interaction_fields, judged_flag,
    webhook_url_or_none,
)
from src.common.path_quote import quote_segment


class DiscordEmbedType(str, Enum):
    """Types of Discord embeds."""
    RICH = "rich"
    IMAGE = "image"
    VIDEO = "video"
    LINK = "link"
    ARTICLE = "article"


class DiscordChannelType(int, Enum):
    """Discord channel type codes."""
    GUILD_TEXT = 0
    DM = 1
    GUILD_VOICE = 2
    GROUP_DM = 3
    GUILD_CATEGORY = 4
    GUILD_ANNOUNCEMENT = 5
    ANNOUNCEMENT_THREAD = 10
    PUBLIC_THREAD = 11
    PRIVATE_THREAD = 12
    GUILD_STAGE_VOICE = 13
    GUILD_DIRECTORY = 14
    GUILD_FORUM = 15


@dataclass
class DiscordEmbedFooter:
    """Footer section of a Discord embed."""
    text: str
    icon_url: str = ""
    proxy_icon_url: str = ""


@dataclass
class DiscordEmbedImage:
    """Image section of a Discord embed."""
    url: str
    proxy_url: str = ""
    height: int = 0
    width: int = 0


@dataclass
class DiscordEmbedField:
    """A field in a Discord embed."""
    name: str
    value: str
    inline: bool = False


@dataclass
class DiscordEmbed:
    """Represents a Discord rich embed."""
    title: str = ""
    description: str = ""
    url: str = ""
    color: int = 0
    timestamp: str = ""
    footer: Optional[DiscordEmbedFooter] = None
    image: Optional[DiscordEmbedImage] = None
    thumbnail: Optional[DiscordEmbedImage] = None
    fields: List[DiscordEmbedField] = field(default_factory=list)
    embed_type: DiscordEmbedType = DiscordEmbedType.RICH

    def to_dict(self) -> Dict[str, Any]:
        """Convert embed to API-compatible dict (judged)."""
        return clean_embed_dict(self)


@dataclass
class DiscordMessage:
    """Represents a Discord message."""
    channel_id: str
    content: str = ""
    embeds: List[DiscordEmbed] = field(default_factory=list)
    message_id: str = ""
    author_id: str = ""
    author_username: str = ""
    guild_id: str = ""
    timestamp: str = ""
    mention_everyone: bool = False
    mentions: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DiscordSlashCommand:
    """Represents a Discord slash command registration."""
    name: str
    description: str
    options: List[Dict[str, Any]] = field(default_factory=list)
    guild_id: Optional[str] = None
    application_id: str = ""
    command_id: str = ""
    default_permission: bool = True


@dataclass
class DiscordInteraction:
    """Represents a received Discord interaction."""
    id: str
    type: int
    token: str
    guild_id: str = ""
    channel_id: str = ""
    user_id: str = ""
    command_name: str = ""
    options: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DiscordGuild:
    """Represents a Discord server (guild)."""
    id: str
    name: str
    icon: str = ""
    owner_id: str = ""
    member_count: int = 0
    approximate_member_count: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


class DiscordAdapter(BaseIntegrationAdapter):
    """
    Discord integration adapter for Jarvis AI OS.

    Supports:
    - Sending messages to channels and DMs
    - Receiving messages via webhook gateway
    - Rich embeds and attachments
    - Slash command creation and handling
    - Server (guild) and user management
    - Webhook-based messaging
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the Discord adapter.

        Args:
            config: Integration config with bot token (access_token).
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://discord.com/api/v10/"
        super().__init__(config)
        self._application_id: Optional[str] = None
        self._bot_user_id: Optional[str] = None
        self._bot_username: Optional[str] = None
        self._webhooks: Dict[str, str] = {}
        self._global_rate_limit: float = 0.0

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """
        Connect to Discord API and validate bot token.

        Returns:
            True on success.
        """
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Discord API...")

        try:
            user_data = self._api_call("GET", "users/@me")
            self._bot_user_id = user_data.get("id")
            self._bot_username = user_data.get("username")
            self._application_id = user_data.get("id")  # Bot user = app for bots

            # Fetch actual application info
            try:
                app_data = self._api_call("GET", "oauth2/applications/@me")
                self._application_id = app_data.get("id", self._application_id)
            except Exception:
                pass  # Not all tokens have this scope

            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Discord as %s#%s (ID: %s)",
                user_data.get("username"),
                user_data.get("discriminator", ""),
                user_data.get("id"),
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Discord'
    _disconnect_resets = {"_bot_user_id": None, "_bot_username": None, "_application_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        """Get current adapter status."""
        return self._build_status({
            "bot_user_id": self._bot_user_id,
            "bot_username": self._bot_username,
            "application_id": self._application_id,
            "webhook_count": len(self._webhooks),
        })

    _probe_args = ('GET', 'users/@me')
    _probe_key = 'id'

    # ------------------------------------------------------------------
    # Message sending
    # ------------------------------------------------------------------

    def send_message(self, message: DiscordMessage) -> Dict[str, Any]:
        """
        Send a message to a Discord channel or DM.

        Args:
            message: DiscordMessage with channel_id, content, embeds, etc.

        Returns:
            Created message data.
        """
        channel_id = channel_id_or_none(getattr(message, "channel_id", None))
        content = channel_text_or_none(getattr(message, "content", ""))
        embeds = getattr(message, "embeds", [])
        if channel_id is None or (content is None and not embeds):
            raise self._handle_error("Discord message shape invalid")
        if embeds and not isinstance(embeds, (list, tuple)):
            raise self._handle_error("Discord embeds shape invalid")
        payload: Dict[str, Any] = {"content": content or ""}
        if embeds:
            payload["embeds"] = [clean_embed_dict(e) for e in list(embeds)[:10]]
        if judged_flag(getattr(message, "mention_everyone", False)):
            payload["allowed_mentions"] = {"parse": ["everyone"]}
        # extra never overrides judged payload / mentions / credentials
        return self._api_call(
            "POST",
            f"channels/{quote_segment(channel_id)}/messages",
            json_body=payload,
        )

    def send_text(self, channel_id: str, content: str) -> Dict[str, Any]:
        """Send a simple text message."""
        msg = DiscordMessage(channel_id=channel_id, content=content)
        return self.send_message(msg)

    def send_embed(self, channel_id: str, embed: DiscordEmbed,
                   content: str = "") -> Dict[str, Any]:
        """
        Send a message with a rich embed.

        Args:
            channel_id: Target channel ID.
            embed: DiscordEmbed to send.
            content: Optional plain text content.

        Returns:
            Created message data.
        """
        msg = DiscordMessage(
            channel_id=channel_id,
            content=content,
            embeds=[embed],
        )
        return self.send_message(msg)

    def send_embeds(self, channel_id: str,
                    embeds: List[DiscordEmbed],
                    content: str = "") -> Dict[str, Any]:
        """Send a message with multiple embeds (up to 10)."""
        if not isinstance(embeds, (list, tuple)):
            raise self._handle_error("Discord embeds shape invalid")
        msg = DiscordMessage(
            channel_id=channel_id,
            content=content,
            embeds=list(embeds)[:10],
        )
        return self.send_message(msg)

    def edit_message(self, channel_id: str, message_id: str,
                     content: str = "",
                     embeds: Optional[List[DiscordEmbed]] = None
                     ) -> Dict[str, Any]:
        """Edit an existing message."""
        payload: Dict[str, Any] = {"content": channel_text_or_none(content) or ""}
        if embeds is not None:
            if not isinstance(embeds, (list, tuple)):
                raise self._handle_error("Discord embeds shape invalid")
            payload["embeds"] = [clean_embed_dict(e) for e in list(embeds)[:10]]
        return self._api_call(
            "PATCH",
            f"channels/{quote_segment(channel_id)}/messages/{quote_segment(message_id)}",
            json_body=payload,
        )

    def delete_message(self, channel_id: str, message_id: str) -> bool:
        """Delete a message. Returns True on success."""
        return self._delete_bool(f"channels/{quote_segment(channel_id)}/messages/{quote_segment(message_id)}")

    def get_channel_messages(self, channel_id: str, limit: int = 50,
                             around: Optional[str] = None,
                             before: Optional[str] = None,
                             after: Optional[str] = None
                             ) -> List[DiscordMessage]:
        """
        Get messages from a channel.

        Args:
            channel_id: Channel ID.
            limit: Max messages (1-100).
            around: Get messages around this snowflake.
            before: Get messages before this snowflake.
            after: Get messages after this snowflake.

        Returns:
            List of DiscordMessage objects.
        """
        params: Dict[str, Any] = {"limit": min(limit, 100)}
        if around:
            params["around"] = around
        if before:
            params["before"] = before
        if after:
            params["after"] = after

        data = self._api_call(
            "GET", f"channels/{quote_segment(channel_id)}/messages", params=params,
        )
        messages: List[DiscordMessage] = []
        for msg_data in data:
            author = msg_data.get("author", {})
            messages.append(DiscordMessage(
                channel_id=msg_data.get("channel_id", channel_id),
                content=msg_data.get("content", ""),
                message_id=msg_data.get("id", ""),
                author_id=author.get("id", ""),
                author_username=author.get("username", ""),
                guild_id=msg_data.get("guild_id", ""),
                timestamp=msg_data.get("timestamp", ""),
                mention_everyone=msg_data.get("mention_everyone", False),
                mentions=[m.get("id", "") for m in msg_data.get("mentions", [])],
                extra=msg_data,
            ))
        return messages

    # ------------------------------------------------------------------
    # DM support
    # ------------------------------------------------------------------

    def create_dm(self, user_id: str) -> str:
        """
        Create or get a DM channel with a user.

        Args:
            user_id: User ID to DM.

        Returns:
            DM channel ID.
        """
        data = self._api_call(
            "POST", "users/@me/channels",
            json_body={"recipient_id": user_id},
        )
        return data.get("id", "")

    def send_dm(self, user_id: str, content: str = "",
                embed: Optional[DiscordEmbed] = None) -> Dict[str, Any]:
        """
        Send a direct message to a user.

        Args:
            user_id: Target user ID.
            content: Message text.
            embed: Optional rich embed.

        Returns:
            Created message data.
        """
        channel_id = self.create_dm(user_id)
        msg = DiscordMessage(channel_id=channel_id, content=content)
        if embed:
            msg.embeds = [embed]
        return self.send_message(msg)

    # ------------------------------------------------------------------
    # Slash commands
    # ------------------------------------------------------------------

    def register_slash_command(self, command: DiscordSlashCommand) -> Dict[str, Any]:
        """
        Register a global or guild slash command.

        Args:
            command: Command definition.

        Returns:
            Created command data.
        """
        if not self._application_id:
            raise self._handle_error("Not connected: no application ID")

        name = channel_text_or_none(getattr(command, "name", ""))
        desc = channel_text_or_none(getattr(command, "description", ""))
        if not name or not desc:
            raise self._handle_error("Discord command shape invalid")
        payload: Dict[str, Any] = {"name": name[:32], "description": desc[:100]}
        if isinstance(getattr(command, "options", None), (list, tuple)):
            payload["options"] = [o for o in list(command.options)[:25]
                                  if isinstance(o, dict)]
        if not judged_flag(command.default_permission):
            payload["default_permission"] = False

        if command.guild_id:
            path = (f"applications/{quote_segment(self._application_id)}/"
                    f"guilds/{quote_segment(command.guild_id)}/commands")
        else:
            path = f"applications/{quote_segment(self._application_id)}/commands"

        return self._api_call("POST", path, json_body=payload)

    def list_slash_commands(self, guild_id: Optional[str] = None
                            ) -> List[Dict[str, Any]]:
        """List all registered slash commands."""
        if not self._application_id:
            raise self._handle_error("Not connected: no application ID")

        if guild_id:
            path = (f"applications/{quote_segment(self._application_id)}/"
                    f"guilds/{quote_segment(guild_id)}/commands")
        else:
            path = f"applications/{quote_segment(self._application_id)}/commands"

        return self._api_call("GET", path)

    def delete_slash_command(self, command_id: str,
                             guild_id: Optional[str] = None) -> bool:
        """Delete a slash command. Returns True on success."""
        if not self._application_id:
            raise self._handle_error("Not connected: no application ID")

        if guild_id:
            path = (f"applications/{quote_segment(self._application_id)}/"
                    f"guilds/{quote_segment(guild_id)}/commands/{quote_segment(command_id)}")
        else:
            path = f"applications/{quote_segment(self._application_id)}/commands/{quote_segment(command_id)}"

        return self._call_bool("DELETE", path)

    def parse_interaction(self, payload: Dict[str, Any]) -> DiscordInteraction:
        """
        Parse an incoming interaction payload.

        Args:
            payload: Raw JSON payload from Discord.

        Returns:
            DiscordInteraction object.
        """
        judged = clean_interaction_fields(payload)
        return DiscordInteraction(
            **judged,
            raw=payload if isinstance(payload, dict) else {},
        )

    def respond_to_interaction(self, interaction: DiscordInteraction,
                               content: str = "",
                               embeds: Optional[List[DiscordEmbed]] = None,
                               ephemeral: bool = False) -> bool:
        """
        Send a response to an interaction (within 3 seconds).

        Args:
            interaction: The interaction to respond to.
            content: Response text.
            embeds: Optional rich embeds.
            ephemeral: Whether response is only visible to the user.

        Returns:
            True on success.
        """
        data: Dict[str, Any] = {"content": channel_text_or_none(content) or ""}
        if embeds and isinstance(embeds, (list, tuple)):
            data["embeds"] = [clean_embed_dict(e) for e in list(embeds)[:10]]
        if judged_flag(ephemeral):
            data["flags"] = 64  # EPHEMERAL flag

        payload = {
            "type": 4,  # CHANNEL_MESSAGE_WITH_SOURCE
            "data": data,
        }

        return self._call_bool(
            "POST",
            f"interactions/{quote_segment(interaction.id)}/{quote_segment(interaction.token)}/callback",
            json_body=payload,
        )

    # ------------------------------------------------------------------
    # Server / guild management
    # ------------------------------------------------------------------

    def list_guilds(self, limit: int = 200,
                    before: Optional[str] = None,
                    after: Optional[str] = None) -> List[DiscordGuild]:
        """
        List guilds the bot is a member of.

        Args:
            limit: Max number of guilds (1-200).
            before: Get guilds before this snowflake.
            after: Get guilds after this snowflake.

        Returns:
            List of DiscordGuild objects.
        """
        params: Dict[str, Any] = {"limit": channel_limit(limit, 200, 200)}
        if before:
            params["before"] = before
        if after:
            params["after"] = after

        data = self._api_call("GET", "users/@me/guilds", params=params)
        guilds: List[DiscordGuild] = []
        for g in data if isinstance(data, (list, tuple)) else []:
            if not isinstance(g, dict):
                continue
            count = g.get("approximate_member_count")
            guilds.append(DiscordGuild(
                id=channel_id_or_none(g.get("id")) or "",
                name=channel_text_or_none(g.get("name")) or "",
                icon=channel_text_or_none(g.get("icon")) or "",
                owner_id=channel_id_or_none(g.get("owner_id")) or "",
                approximate_member_count=count if isinstance(count, int)
                and not isinstance(count, bool) and count >= 0 else 0,
                extra={},
            ))
        return guilds

    def get_guild(self, guild_id: str,
                  with_counts: bool = False) -> DiscordGuild:
        """Get details for a specific guild."""
        params = {"with_counts": "true"} if judged_flag(with_counts) else {}
        g = self._api_call("GET", f"guilds/{quote_segment(guild_id)}", params=params)
        return DiscordGuild(
            id=g.get("id", guild_id),
            name=g.get("name", ""),
            icon=g.get("icon", ""),
            owner_id=g.get("owner_id", ""),
            member_count=g.get("member_count", 0),
            approximate_member_count=g.get("approximate_member_count", 0),
            extra=g,
        )

    def list_guild_channels(self, guild_id: str) -> List[Dict[str, Any]]:
        """List all channels in a guild."""
        return self._api_call("GET", f"guilds/{quote_segment(guild_id)}/channels")

    # ------------------------------------------------------------------
    # User management
    # ------------------------------------------------------------------

    def get_user(self, user_id: str) -> Dict[str, Any]:
        """Get user info by ID."""
        return self._api_call("GET", f"users/{quote_segment(user_id)}")

    def get_guild_member(self, guild_id: str,
                         user_id: str) -> Dict[str, Any]:
        """Get guild member info."""
        return self._api_call("GET", f"guilds/{quote_segment(guild_id)}/members/{quote_segment(user_id)}")

    def list_guild_members(self, guild_id: str, limit: int = 100,
                           after: Optional[str] = None
                           ) -> List[Dict[str, Any]]:
        """List members of a guild."""
        params: Dict[str, Any] = {"limit": channel_limit(limit, 100, 1000)}
        if after:
            params["after"] = after
        return self._api_call(
            "GET", f"guilds/{quote_segment(guild_id)}/members", params=params,
        )

    # ------------------------------------------------------------------
    # Webhook support
    # ------------------------------------------------------------------

    def register_webhook(self, name: str, webhook_url: str) -> None:
        """Register a named webhook URL (https only, judged)."""
        judged_name = channel_text_or_none(name)
        judged_url = webhook_url_or_none(webhook_url)
        if not judged_name or len(judged_name) > 64 or not judged_url:
            raise self._handle_error("Discord webhook shape invalid")
        self._webhooks[judged_name] = judged_url

    def send_via_webhook(self, webhook_name: str,
                         content: str = "",
                         embeds: Optional[List[DiscordEmbed]] = None,
                         username: str = "",
                         avatar_url: str = "") -> Dict[str, Any]:
        """
        Send a message via a registered webhook (no bot token needed).

        Args:
            webhook_name: Name of registered webhook.
            content: Message text.
            embeds: Optional rich embeds.
            username: Override webhook username.
            avatar_url: Override webhook avatar.

        Returns:
            Response data.
        """
        if not isinstance(webhook_name, str) or webhook_name not in self._webhooks:
            raise self._handle_error("Unknown webhook")

        url = self._webhooks[webhook_name]
        payload: Dict[str, Any] = {"content": channel_text_or_none(content) or ""}
        if embeds and isinstance(embeds, (list, tuple)):
            payload["embeds"] = [clean_embed_dict(e) for e in list(embeds)[:10]]
        judged_user = channel_text_or_none(username)
        if judged_user:
            payload["username"] = judged_user[:80]
        judged_avatar = webhook_url_or_none(avatar_url)
        if judged_avatar:
            payload["avatar_url"] = judged_avatar

        try:
            import urllib.request
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                body = resp.read().decode("utf-8")
                if resp.status in (200, 204):
                    return json.loads(body) if body else {"ok": True}
                raise self._handle_error(
                    f"Webhook failed with {resp.status}",
                    status_code=resp.status,
                    response_body=body,
                )
        except IntegrationError:
            raise
        except Exception as e:
            raise self._handle_error(f"Webhook error: {e}")

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _api_call(self, method: str, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  json_body: Optional[Dict[str, Any]] = None) -> Any:
        """
        Make a Discord API call.

        Handles rate limiting per Discord's global and per-route limits.
        """
        self._check_rate_limit()

        # Global rate limit check
        now = time.time()
        if self._global_rate_limit > now:
            wait = self._global_rate_limit - now
            if wait > 5:
                raise RateLimitError(
                    f"Global rate limit active, retry after {wait:.1f}s",
                    retry_after=wait,
                    adapter_name=self.config.name,
                )
            time.sleep(wait)

        self._mark_request()

        url = self._build_url(path)
        token = self.config.access_token or self.config.api_key or ""
        headers = {
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "Jarvis-AI-OS (https://jarvis.ai, 1.0)",
        }

        body_str = json.dumps(json_body) if json_body else ""
        self._log_request(method, url, headers, body_str or params)

        try:
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"

            data = body_str.encode("utf-8") if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method,
            )

            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                resp_body = resp.read().decode("utf-8")
                self._log_response(method, url, resp.status, resp_body)

                # Check remaining rate limit
                remaining = resp.headers.get("X-RateLimit-Remaining")
                reset_after = resp.headers.get("X-RateLimit-Reset-After")
                if remaining == "0" and reset_after:
                    self._set_rate_limit_cooldown(reset_after)

                if resp.status == 204:
                    return {}
                return json.loads(resp_body)

        except urllib.error.HTTPError as e:
            resp_body = e.read().decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)

            if e.code == 429:
                try:
                    error_data = json.loads(resp_body)
                    retry_after = self._set_rate_limit_cooldown(
                        error_data.get("retry_after", 1),
                        global_limit=bool(error_data.get("global")))
                    self._rate_limit_hits += 1
                    raise RateLimitError(
                        f"Discord rate limited: retry after {retry_after}s",
                        retry_after=retry_after,
                        adapter_name=self.config.name,
                    )
                except (json.JSONDecodeError, ValueError):
                    raise RateLimitError(
                        "Discord rate limited (HTTP 429)",
                        adapter_name=self.config.name,
                    )

            if e.code == 401:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Authentication failed: invalid bot token",
                    status_code=401,
                    response_body=resp_body,
                )

            raise self._handle_error(
                f"Discord API error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=resp_body,
            )
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request failed: {e}")
