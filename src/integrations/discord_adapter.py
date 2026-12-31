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
from src.common.discord_value import (
    channel_limit, clean_embed_dict, discord_base_url_or_raise,
    discord_body_or_raise,
    discord_command_name_or_raise, discord_content_or_raise,
    discord_count_value, discord_embed_list_or_raise,
    discord_error_envelope, discord_extra_clean,
    discord_id_or_raise, discord_id_value, discord_json_loads,
    discord_name_value,
    discord_options_or_raise, discord_params_or_raise,
    discord_rows, discord_text_or_raise, discord_text_value,
    discord_token_or_raise, discord_webhook_name_or_raise,
    discord_webhook_url_or_raise, judged_flag,
)
from src.common.channel_value import (
    clean_interaction_fields,
    credential_or_none as _credential_or_none,
    webhook_url_or_none,
)
from src.common.path_quote import quote_segment
from src.common.policy_value import DOT_SEGMENTS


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
        # discord-check: evil/http/lookalike base_url rode and
        # the bot token would go to any host.
        config.base_url = discord_base_url_or_raise(config.base_url)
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
            # discord-check: {} / list / garbage id read CONNECTED.
            if type(user_data) is not dict \
                    or discord_error_envelope(user_data):
                raise self._handle_error("Discord connect shape invalid")
            bot_id = discord_id_value(user_data.get("id"))
            username = discord_name_value(user_data.get("username"), 128)
            if not bot_id or not username:
                raise self._handle_error("Discord connect shape invalid")
            self._bot_user_id = bot_id
            self._bot_username = username
            self._application_id = bot_id

            try:
                app_data = self._api_call("GET", "oauth2/applications/@me")
                if type(app_data) is dict:
                    app_id = discord_id_value(app_data.get("id"))
                    if app_id:
                        self._application_id = app_id
            except Exception:
                pass  # Not all tokens have this scope

            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Discord as %s (ID: %s)", username, bot_id)
            return True
        except IntegrationError:
            self._status = ConnectionStatus.ERROR
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(
                f"Connection error: {type(e).__name__}")

    _disconnect_label = 'Discord'
    _disconnect_resets = {"_bot_user_id": None, "_bot_username": None, "_application_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        """Get current adapter status."""
        # discord-check: tampered fields rode / crashed len().
        return self._build_status({
            "bot_user_id": discord_id_value(self._bot_user_id) or None,
            "bot_username": discord_name_value(
                self._bot_username, 128) or None,
            "application_id": discord_id_value(
                self._application_id) or None,
            "webhook_count": len(self._webhooks)
            if type(self._webhooks) is dict else 0,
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
        try:
            channel_id = discord_id_or_raise(
                getattr(message, "channel_id", None), "channel_id")
            embeds = discord_embed_list_or_raise(
                getattr(message, "embeds", []))
            content = discord_content_or_raise(
                getattr(message, "content", ""),
                allow_empty=bool(embeds))
        except ValueError:
            raise self._handle_error("Discord message shape invalid") from None
        if not content and not embeds:
            raise self._handle_error("Discord message shape invalid")
        payload: Dict[str, Any] = {"content": content}
        if embeds:
            payload["embeds"] = embeds
        # discord-check: absent allowed_mentions lets Discord
        # parse @everyone/@here/roles by default; only an exact
        # mention_everyone flag may ping everyone.
        payload["allowed_mentions"] = {"parse": ["everyone"]} \
            if judged_flag(getattr(message, "mention_everyone", False)) \
            else {"parse": []}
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
        msg = DiscordMessage(
            channel_id=channel_id, content=content, embeds=embeds)
        return self.send_message(msg)

    def edit_message(self, channel_id: str, message_id: str,
                     content: str = "",
                     embeds: Optional[List[DiscordEmbed]] = None
                     ) -> Dict[str, Any]:
        """Edit an existing message."""
        try:
            cid = discord_id_or_raise(channel_id, "channel_id")
            mid = discord_id_or_raise(message_id, "message_id")
            judged_embeds = discord_embed_list_or_raise(embeds) \
                if embeds is not None else None
            judged_content = discord_content_or_raise(
                content, allow_empty=bool(judged_embeds))
        except ValueError:
            raise self._handle_error("Discord message shape invalid") from None
        if not judged_content and not judged_embeds:
            raise self._handle_error("Discord message shape invalid")
        payload: Dict[str, Any] = {
            "content": judged_content,
            "allowed_mentions": {"parse": []},
        }
        if judged_embeds is not None:
            payload["embeds"] = judged_embeds
        return self._api_call(
            "PATCH",
            f"channels/{quote_segment(cid)}/messages/{quote_segment(mid)}",
            json_body=payload,
        )

    def delete_message(self, channel_id: str, message_id: str) -> bool:
        """Delete a message. Returns True on success."""
        try:
            cid = discord_id_or_raise(channel_id, "channel_id")
            mid = discord_id_or_raise(message_id, "message_id")
        except ValueError:
            raise self._handle_error("Discord message shape invalid") from None
        return self._call_bool(
            "DELETE",
            f"channels/{quote_segment(cid)}/messages/{quote_segment(mid)}")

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
        try:
            cid = discord_id_or_raise(channel_id, "channel_id")
            params: Dict[str, Any] = {
                "limit": channel_limit(limit, 50, 100)}
            for key, val in (("around", around), ("before", before),
                             ("after", after)):
                if val is not None:
                    params[key] = discord_id_or_raise(val, key)
        except ValueError:
            raise self._handle_error("Discord message shape invalid") from None
        data = self._api_call(
            "GET", f"channels/{quote_segment(cid)}/messages",
            params=params)
        messages: List[DiscordMessage] = []
        for msg_data in discord_rows(data, 100):
            author = msg_data.get("author") \
                if type(msg_data.get("author")) is dict else {}
            mentions = []
            raw_mentions = msg_data.get("mentions")
            if type(raw_mentions) is list:
                for mention in raw_mentions[:100000]:
                    mid = discord_id_value(
                        mention.get("id")
                        if type(mention) is dict else None)
                    if mid and mid not in mentions:
                        mentions.append(mid)
                        if len(mentions) >= 100:
                            break
            messages.append(DiscordMessage(
                channel_id=discord_id_value(
                    msg_data.get("channel_id")) or cid,
                content=discord_text_value(msg_data.get("content")),
                message_id=discord_id_value(msg_data.get("id")),
                author_id=discord_id_value(author.get("id")),
                author_username=discord_name_value(
                    author.get("username"), 128),
                guild_id=discord_id_value(msg_data.get("guild_id")),
                timestamp=discord_text_value(
                    msg_data.get("timestamp"), 64),
                mention_everyone=judged_flag(
                    msg_data.get("mention_everyone")),
                mentions=mentions,
                extra={},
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
        try:
            uid = discord_id_or_raise(user_id, "user_id")
        except ValueError:
            raise self._handle_error("Discord user shape invalid") from None
        data = self._api_call(
            "POST", "users/@me/channels",
            json_body={"recipient_id": uid},
        )
        channel_id = discord_id_value(
            data.get("id") if type(data) is dict else None)
        if not channel_id or discord_error_envelope(data):
            raise self._handle_error("Discord DM shape invalid")
        return channel_id

    def send_dm(self, user_id: str, content: str = "",
                embed: Optional[DiscordEmbed] = None) -> Dict[str, Any]:
        """Send a direct message to a user."""
        # Validate before creating the DM channel (side effect).
        try:
            discord_id_or_raise(user_id, "user_id")
            embeds = discord_embed_list_or_raise(
                [embed] if embed is not None else [])
            discord_content_or_raise(content, allow_empty=bool(embeds))
        except ValueError:
            raise self._handle_error("Discord message shape invalid") from None
        channel_id = self.create_dm(user_id)
        msg = DiscordMessage(channel_id=channel_id, content=content)
        if embed is not None:
            msg.embeds = [embed]
        return self.send_message(msg)

    # ------------------------------------------------------------------
    # Slash commands
    # ------------------------------------------------------------------

    def _app_id_or_raise(self) -> str:
        app_id = discord_id_value(self._application_id)
        if not app_id:
            raise self._handle_error("Not connected: no application ID")
        return app_id

    def _bool_call(self, method: str, path: str, **kwargs: Any) -> bool:
        # Single authority: base _call_bool (ci40).
        return self._call_bool(method, path, **kwargs)

    def register_slash_command(self, command: DiscordSlashCommand) -> Dict[str, Any]:
        """
        Register a global or guild slash command.

        Args:
            command: Command definition.

        Returns:
            Created command data.
        """
        app_id = self._app_id_or_raise()
        try:
            payload: Dict[str, Any] = {
                "name": discord_command_name_or_raise(
                    getattr(command, "name", "")),
                "description": discord_text_or_raise(
                    getattr(command, "description", ""),
                    "description", 100),
            }
            options = discord_options_or_raise(
                getattr(command, "options", None))
            guild_id = getattr(command, "guild_id", None)
            judged_guild = discord_id_or_raise(guild_id, "guild_id") \
                if guild_id is not None else None
        except ValueError:
            raise self._handle_error("Discord command shape invalid") from None
        if options:
            payload["options"] = options
        if not judged_flag(getattr(command, "default_permission", True)):
            payload["default_permission"] = False
        if judged_guild:
            path = (f"applications/{quote_segment(app_id)}/"
                    f"guilds/{quote_segment(judged_guild)}/commands")
        else:
            path = f"applications/{quote_segment(app_id)}/commands"
        return self._api_call("POST", path, json_body=payload)

    def list_slash_commands(self, guild_id: Optional[str] = None
                            ) -> List[Dict[str, Any]]:
        """List all registered slash commands."""
        app_id = self._app_id_or_raise()
        try:
            judged_guild = discord_id_or_raise(guild_id, "guild_id") \
                if guild_id is not None else None
        except ValueError:
            raise self._handle_error("Discord command shape invalid") from None
        if judged_guild:
            path = (f"applications/{quote_segment(app_id)}/"
                    f"guilds/{quote_segment(judged_guild)}/commands")
        else:
            path = f"applications/{quote_segment(app_id)}/commands"
        data = self._api_call("GET", path)
        return [discord_extra_clean(row) for row in discord_rows(data)]

    def delete_slash_command(self, command_id: str,
                             guild_id: Optional[str] = None) -> bool:
        """Delete a slash command. Returns True on success."""
        app_id = self._app_id_or_raise()
        try:
            cid = discord_id_or_raise(command_id, "command_id")
            judged_guild = discord_id_or_raise(guild_id, "guild_id") \
                if guild_id is not None else None
        except ValueError:
            raise self._handle_error("Discord command shape invalid") from None
        if judged_guild:
            path = (f"applications/{quote_segment(app_id)}/"
                    f"guilds/{quote_segment(judged_guild)}/"
                    f"commands/{quote_segment(cid)}")
        else:
            path = (f"applications/{quote_segment(app_id)}/"
                    f"commands/{quote_segment(cid)}")
        return self._bool_call("DELETE", path)

    def parse_interaction(self, payload: Dict[str, Any]) -> DiscordInteraction:
        """
        Parse an incoming interaction payload.

        Args:
            payload: Raw JSON payload from Discord.

        Returns:
            DiscordInteraction object.
        """
        judged = clean_interaction_fields(payload)
        # discord-check: raw rode the interaction token verbatim.
        return DiscordInteraction(
            **judged, raw=discord_extra_clean(payload))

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
        try:
            iid = discord_id_or_raise(
                getattr(interaction, "id", None), "interaction_id")
            token = discord_token_or_raise(
                getattr(interaction, "token", None),
                "interaction token")
            judged_embeds = discord_embed_list_or_raise(embeds)
            judged_content = discord_content_or_raise(
                content, allow_empty=bool(judged_embeds))
        except ValueError:
            raise self._handle_error(
                "Discord interaction shape invalid") from None
        data: Dict[str, Any] = {
            "content": judged_content,
            "allowed_mentions": {"parse": []},
        }
        if judged_embeds:
            data["embeds"] = judged_embeds
        if judged_flag(ephemeral):
            data["flags"] = 64
        payload = {"type": 4, "data": data}
        return self._bool_call(
            "POST",
            f"interactions/{quote_segment(iid)}/"
            f"{quote_segment(token)}/callback",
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
        try:
            params: Dict[str, Any] = {
                "limit": channel_limit(limit, 200, 200)}
            for key, val in (("before", before), ("after", after)):
                if val is not None:
                    params[key] = discord_id_or_raise(val, key)
        except ValueError:
            raise self._handle_error("Discord guild shape invalid") from None
        data = self._api_call("GET", "users/@me/guilds", params=params)
        return [DiscordGuild(
            id=discord_id_value(g.get("id")),
            name=discord_name_value(g.get("name"), 256),
            icon=discord_text_value(g.get("icon"), 128),
            owner_id=discord_id_value(g.get("owner_id")),
            approximate_member_count=discord_count_value(
                g.get("approximate_member_count")),
            extra={},
        ) for g in discord_rows(data, 200)]

    def get_guild(self, guild_id: str,
                  with_counts: bool = False) -> DiscordGuild:
        """Get details for a specific guild."""
        try:
            gid = discord_id_or_raise(guild_id, "guild_id")
        except ValueError:
            raise self._handle_error("Discord guild shape invalid") from None
        params = {"with_counts": "true"} if judged_flag(with_counts) else {}
        g = self._api_call(
            "GET", f"guilds/{quote_segment(gid)}", params=params)
        if type(g) is not dict or discord_error_envelope(g) \
                or discord_id_value(g.get("id")) != gid:
            raise self._handle_error("Discord guild shape invalid")
        return DiscordGuild(
            id=gid,
            name=discord_name_value(g.get("name"), 256),
            icon=discord_text_value(g.get("icon"), 128),
            owner_id=discord_id_value(g.get("owner_id")),
            member_count=discord_count_value(g.get("member_count")),
            approximate_member_count=discord_count_value(
                g.get("approximate_member_count")),
            extra={},
        )

    def list_guild_channels(self, guild_id: str) -> List[Dict[str, Any]]:
        """List all channels in a guild."""
        try:
            gid = discord_id_or_raise(guild_id, "guild_id")
        except ValueError:
            raise self._handle_error("Discord guild shape invalid") from None
        data = self._api_call(
            "GET", f"guilds/{quote_segment(gid)}/channels")
        return [discord_extra_clean(row) for row in discord_rows(data)]

    # ------------------------------------------------------------------
    # User management
    # ------------------------------------------------------------------

    def get_user(self, user_id: str) -> Dict[str, Any]:
        """Get user info by ID."""
        try:
            uid = discord_id_or_raise(user_id, "user_id")
        except ValueError:
            raise self._handle_error("Discord user shape invalid") from None
        data = self._api_call("GET", f"users/{quote_segment(uid)}")
        if type(data) is not dict or discord_error_envelope(data) \
                or discord_id_value(data.get("id")) != uid:
            raise self._handle_error("Discord user shape invalid")
        cleaned = discord_extra_clean(data)
        cleaned["id"] = uid
        if "username" in cleaned:
            cleaned["username"] = discord_name_value(
                data.get("username"), 128)
        return cleaned

    def get_guild_member(self, guild_id: str,
                         user_id: str) -> Dict[str, Any]:
        """Get guild member info."""
        try:
            gid = discord_id_or_raise(guild_id, "guild_id")
            uid = discord_id_or_raise(user_id, "user_id")
        except ValueError:
            raise self._handle_error("Discord user shape invalid") from None
        data = self._api_call(
            "GET",
            f"guilds/{quote_segment(gid)}/members/{quote_segment(uid)}")
        if type(data) is not dict or discord_error_envelope(data):
            raise self._handle_error("Discord user shape invalid")
        return discord_extra_clean(data)

    def list_guild_members(self, guild_id: str, limit: int = 100,
                           after: Optional[str] = None
                           ) -> List[Dict[str, Any]]:
        """List members of a guild."""
        try:
            gid = discord_id_or_raise(guild_id, "guild_id")
            params: Dict[str, Any] = {
                "limit": channel_limit(limit, 100, 1000)}
            if after is not None:
                params["after"] = discord_id_or_raise(after, "after")
        except ValueError:
            raise self._handle_error("Discord user shape invalid") from None
        data = self._api_call(
            "GET", f"guilds/{quote_segment(gid)}/members",
            params=params)
        rows = data if type(data) is list else []
        out = []
        for row in rows[:100000]:
            if type(row) is not dict:
                continue
            user = row.get("user") if type(row.get("user")) is dict else {}
            if not discord_id_value(user.get("id")):
                continue
            out.append(discord_extra_clean(row))
            if len(out) >= 1000:
                break
        return out

    # ------------------------------------------------------------------
    # Webhook support
    # ------------------------------------------------------------------

    def register_webhook(self, name: str, webhook_url: str) -> None:
        """Register a named Discord webhook URL (judged)."""
        try:
            judged_name = discord_webhook_name_or_raise(name)
            judged_url = discord_webhook_url_or_raise(webhook_url)
        except ValueError:
            raise self._handle_error(
                "Discord webhook shape invalid") from None
        if type(self._webhooks) is not dict:
            self._webhooks = {}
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
        try:
            judged_name = discord_webhook_name_or_raise(webhook_name)
            judged_embeds = discord_embed_list_or_raise(embeds)
            judged_content = discord_content_or_raise(
                content, allow_empty=bool(judged_embeds))
            judged_user = discord_text_or_raise(
                username, "username", 80) if username else ""
        except ValueError:
            raise self._handle_error(
                "Discord webhook shape invalid") from None
        if type(self._webhooks) is not dict \
                or judged_name not in self._webhooks:
            raise self._handle_error("Unknown webhook")
        try:
            # Re-judge on send: a tampered registry must not
            # redirect message content to an arbitrary host.
            url = discord_webhook_url_or_raise(
                self._webhooks[judged_name])
        except ValueError:
            raise self._handle_error(
                "Discord webhook shape invalid") from None
        payload: Dict[str, Any] = {
            "content": judged_content,
            "allowed_mentions": {"parse": []},
        }
        if judged_embeds:
            payload["embeds"] = judged_embeds
        if judged_user:
            payload["username"] = judged_user
        if avatar_url:
            judged_avatar = webhook_url_or_none(avatar_url)
            if not judged_avatar:
                raise self._handle_error(
                    "Discord webhook shape invalid")
            payload["avatar_url"] = judged_avatar
        try:
            import urllib.request
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            timeout = self.config.timeout \
                if type(self.config.timeout) is int \
                and 1 <= self.config.timeout <= 3600 else 30
            with credential_safe_urlopen(req, timeout=timeout) as resp:
                raw = resp.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024:
                    raise self._handle_error("Discord webhook response too large")
                body = raw.decode("utf-8", errors="replace")
                if resp.status in (200, 204):
                    if not body:
                        return {"ok": True}
                    try:
                        parsed = discord_json_loads(body)
                    except ValueError:
                        raise self._handle_error(
                            "Discord webhook response invalid") from None
                    if discord_error_envelope(parsed):
                        raise self._handle_error(
                            "Discord webhook failed")
                    return parsed if type(parsed) is dict else {"ok": True}
                raise self._handle_error(
                    f"Webhook failed with {resp.status}",
                    status_code=resp.status)
        except IntegrationError:
            raise
        except Exception as e:
            raise self._handle_error(
                f"Webhook error: {type(e).__name__}")

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _api_call(self, method: str, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  json_body: Optional[Dict[str, Any]] = None) -> Any:
        """Make a Discord API call (judged transport).

        discord-check: tampered base_url/token, secret params/
        body, unbounded/duplicate-key/NaN responses and raw
        error-body echo rode this face.
        """
        if type(method) is not str or method not in (
                "GET", "POST", "PUT", "PATCH", "DELETE"):
            raise self._handle_error("Discord method shape invalid")
        if type(path) is not str or not path or len(path) > 4096 \
                or "://" in path or path.startswith("//") \
                or "?" in path or "#" in path or "\\" in path \
                or any(ord(ch) <= 0x20 or ord(ch) == 0x7F
                       for ch in path) \
                or any(seg in DOT_SEGMENTS
                       for seg in path.split("/")):
            raise self._handle_error("Discord path shape invalid")
        try:
            self.config.base_url = discord_base_url_or_raise(
                self.config.base_url)
            judged_params = discord_params_or_raise(params)
            judged_body = discord_body_or_raise(json_body)
        except ValueError:
            raise self._handle_error(
                "Discord request shape invalid") from None
        # Central preflight (base _validate_credentials): a fully
        # empty config must fail locally as AuthenticationError
        # naming the missing credential, never ride to the vendor.
        self._validate_credentials()
        token = _credential_or_none(self.config.access_token) \
            or _credential_or_none(self.config.api_key)
        if not token:
            raise self._handle_error(
                "Authentication failed: invalid bot token",
                status_code=401)
        self._check_rate_limit()
        now = time.time()
        global_limit = self._global_rate_limit \
            if type(self._global_rate_limit) in (int, float) \
            and self._global_rate_limit == self._global_rate_limit \
            and abs(float(self._global_rate_limit)) != float("inf") \
            else 0.0
        if global_limit > now:
            wait = global_limit - now
            if wait > 5:
                raise RateLimitError(
                    f"Global rate limit active, retry after {wait:.1f}s",
                    retry_after=wait,
                    adapter_name=self.config.name,
                )
            time.sleep(wait)
        self._mark_request()
        url = self._build_url(path)
        headers = {
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "Jarvis-AI-OS (https://jarvis.ai, 1.0)",
        }
        body_str = json.dumps(judged_body, allow_nan=False) \
            if judged_body else ""
        self._log_request(method, url, headers, body_str or judged_params)
        timeout = self.config.timeout \
            if type(self.config.timeout) is int \
            and 1 <= self.config.timeout <= 3600 else 30
        try:
            import urllib.error
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if judged_params and method == "GET":
                full_url = f"{url}?{urlencode(judged_params)}"
            data = body_str.encode("utf-8") \
                if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method)
            with credential_safe_urlopen(req, timeout=timeout) as resp:
                raw = resp.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024:
                    raise self._handle_error(
                        "Discord response too large")
                resp_body = raw.decode("utf-8", errors="replace")
                self._log_response(method, url, resp.status, resp_body)
                remaining = resp.headers.get("X-RateLimit-Remaining")
                reset_after = resp.headers.get("X-RateLimit-Reset-After")
                if remaining == "0" and reset_after:
                    self._set_rate_limit_cooldown(reset_after)
                if resp.status == 204 or not resp_body:
                    return {}
                try:
                    return discord_json_loads(resp_body)
                except ValueError:
                    raise self._handle_error(
                        "Discord response invalid") from None
        except urllib.error.HTTPError as e:
            try:
                raw = e.read(16 * 1024 * 1024 + 1)
            except Exception:
                raw = b""
            resp_body = raw[:16 * 1024 * 1024].decode(
                "utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)
            if e.code == 429:
                try:
                    error_data = discord_json_loads(resp_body)
                    if type(error_data) is not dict:
                        raise ValueError("shape")
                    retry_after = self._set_rate_limit_cooldown(
                        error_data.get("retry_after", 1),
                        global_limit=error_data.get("global") is True)
                    self._rate_limit_hits += 1
                    raise RateLimitError(
                        f"Discord rate limited: retry after {retry_after}s",
                        retry_after=retry_after,
                        adapter_name=self.config.name,
                    )
                except RateLimitError:
                    raise
                except (ValueError, AttributeError):
                    raise RateLimitError(
                        "Discord rate limited (HTTP 429)",
                        adapter_name=self.config.name,
                    ) from None
            if e.code == 401:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Authentication failed: invalid bot token",
                    status_code=401)
            raise self._handle_error(
                f"Discord API error {e.code}",
                status_code=e.code)
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request failed: {type(e).__name__}")
