"""
Slack Integration Adapter for Jarvis AI OS.

Provides integration with Slack for sending/receiving messages,
interactive components, file uploads, user lookup, webhook support,
and rate limiting.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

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
from src.common.path_quote import quote_segment
from src.common.slack_value import (
    crm_cursor_or_none, crm_email_or_raise,
    crm_limit_or_raise, crm_retry_after,
    slk_channel_or_raise, slk_dict_value,
    slk_enum_or_raise, slk_extra_or_raise,
    slk_id_or_raise, slk_id_value, slk_items_or_raise,
    slk_json_loads, slk_list_or_raise, slk_page,
    slk_response_url_value, slk_text_or_raise,
    slk_text_value, slk_ts_or_raise, slk_ts_value,
    slk_url_or_raise, slk_url_value, slk_user_row,
)
from src.common.policy_value import DOT_SEGMENTS


class SlackMessageType(str, Enum):
    """Types of Slack messages."""
    TEXT = "text"
    BLOCK_KIT = "block_kit"
    ATTACHMENT = "attachment"
    EPHEMERAL = "ephemeral"


class SlackChannelType(str, Enum):
    """Slack channel types."""
    PUBLIC = "public_channel"
    PRIVATE = "private_channel"
    DM = "im"
    GROUP_DM = "mpim"


@dataclass
class SlackMessage:
    """Represents a Slack message."""
    channel: str
    text: str = ""
    blocks: Optional[List[Dict[str, Any]]] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    thread_ts: Optional[str] = None
    user: Optional[str] = None
    ts: Optional[str] = None
    message_type: SlackMessageType = SlackMessageType.TEXT
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # 直构同判定（此前容器 channel/text、extra 覆盖
        # 具名字段原样进载荷）。
        self.channel = slk_channel_or_raise(self.channel)
        self.text = slk_text_or_raise(
            self.text, "text", allow_empty=True)
        if self.blocks is not None:
            self.blocks = slk_list_or_raise(
                self.blocks, "blocks")
        if self.attachments is not None:
            self.attachments = slk_list_or_raise(
                self.attachments, "attachments")
        if self.thread_ts is not None:
            self.thread_ts = slk_ts_or_raise(
                self.thread_ts, "thread_ts")
        if self.user is not None:
            self.user = slk_id_or_raise(self.user, "user")
        if self.ts is not None:
            self.ts = slk_ts_or_raise(self.ts)
        self.message_type = slk_enum_or_raise(
            self.message_type, SlackMessageType,
            "message_type")
        self.extra = slk_extra_or_raise(self.extra)


@dataclass
class SlackUser:
    """Represents a Slack user."""
    id: str
    name: str
    real_name: str = ""
    email: str = ""
    is_bot: bool = False
    is_admin: bool = False
    avatar_url: str = ""
    team_id: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # 直构同判定（此前容器 id/name、is_bot="false"、
        # javascript: avatar 原样骑行）。
        self.id = slk_id_or_raise(self.id, "user id")
        self.name = slk_text_value(self.name, 256)
        self.real_name = slk_text_value(self.real_name, 256)
        self.email = self.email if isinstance(
            self.email, str) and "@" in self.email else ""
        self.is_bot = self.is_bot is True
        self.is_admin = self.is_admin is True
        self.avatar_url = slk_url_value(self.avatar_url)
        self.team_id = slk_id_value(self.team_id)
        self.extra = slk_dict_value(self.extra)


@dataclass
class SlackInteractiveComponent:
    """Represents an interactive component action."""
    action_id: str
    block_id: str
    action_type: str
    value: str = ""
    user_id: str = ""
    channel_id: str = ""
    message_ts: str = ""
    team_id: str = ""
    trigger_id: str = ""
    response_url: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.action_id = slk_text_value(self.action_id, 256)
        self.block_id = slk_text_value(self.block_id, 256)
        self.action_type = slk_text_value(
            self.action_type, 128)
        self.value = slk_text_value(self.value, 4000)
        self.user_id = slk_id_value(self.user_id)
        self.channel_id = slk_id_value(self.channel_id)
        self.message_ts = slk_ts_value(self.message_ts)
        self.team_id = slk_id_value(self.team_id)
        self.trigger_id = slk_text_value(
            self.trigger_id, 512)
        self.response_url = slk_response_url_value(
            self.response_url)
        self.raw = slk_dict_value(self.raw)


def _slack_filename(value):
    text = slk_text_or_raise(
        value, "filename", 512, multiline=False)
    if "/" in text or "\\" in text or text in DOT_SEGMENTS:
        raise ValueError("invalid slack filename")
    return text


class SlackAdapter(BaseIntegrationAdapter):
    """
    Slack integration adapter for Jarvis AI OS.

    Supports:
    - Sending messages to channels (text, blocks, attachments)
    - Receiving messages via webhook or RTM
    - Interactive components (buttons, menus, modals)
    - File uploads
    - User lookup by ID, email, or name
    - Incoming webhook support with signature verification
    - Rate limiting per Slack API guidelines
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize the Slack adapter.

        Args:
            config: Integration configuration. Must have either a bot token
                    (access_token) or webhook URL for basic messaging.
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        super().__init__(config)
        self._bot_user_id: Optional[str] = None
        self._team_id: Optional[str] = None
        self._webhook_urls: Dict[str, str] = {}
        self._last_cursor: Dict[str, str] = {}

    # ------------------------------------------------------------------
    # Base interface implementation
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """
        Establish connection to Slack API and validate credentials.

        Returns:
            True if connection successful.

        Raises:
            AuthenticationError: If token is invalid.
        """
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Slack API...")

        try:
            # Use auth.test to validate token
            result = self._api_call("auth.test")
            if result.get("ok") is True and slk_id_value(
                    result.get("user_id")):
                self._bot_user_id = slk_id_value(
                    result.get("user_id"))
                self._team_id = slk_id_value(
                    result.get("team_id")) or None
                self._status = ConnectionStatus.CONNECTED
                self._connected_at = time.time()
                self._logger.info(
                    "Connected to Slack as %s (team: %s)",
                    slk_text_value(result.get("user"), 256),
                    slk_text_value(result.get("team"), 256),
                )
                return True
            else:
                error_msg = slk_text_value(
                    result.get("error"), 256) or "Unknown error"
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    f"Slack auth failed: {error_msg}", status_code=401
                )
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Slack'
    _disconnect_resets = {"_bot_user_id": None, "_team_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        """
        Get current adapter status.

        Returns:
            IntegrationStatus with Slack-specific extra info.
        """
        return self._build_status({
            "bot_user_id": self._bot_user_id,
            "team_id": self._team_id,
            "webhook_count": len(self._webhook_urls),
        })

    _probe_args = ('auth.test',)
    _probe_truthy_key = 'ok'

    # ------------------------------------------------------------------
    # Message sending
    # ------------------------------------------------------------------

    def send_message(self, message: SlackMessage) -> Dict[str, Any]:
        """
        Send a message to a Slack channel.

        Args:
            message: SlackMessage with channel, text, blocks, etc.

        Returns:
            API response data including message ts.

        Raises:
            IntegrationError: If message send fails.
        """
        # 篡改后重判定（构造后改字段照发此前成立）。
        message = SlackMessage(
            channel=message.channel, text=message.text,
            blocks=message.blocks,
            attachments=message.attachments,
            thread_ts=message.thread_ts, user=message.user,
            ts=message.ts, message_type=message.message_type,
            extra=message.extra)
        payload: Dict[str, Any] = {
            "channel": message.channel,
            "text": message.text,
        }

        if message.blocks:
            payload["blocks"] = message.blocks
        if message.attachments:
            payload["attachments"] = message.attachments
        if message.thread_ts:
            payload["thread_ts"] = message.thread_ts
        if message.extra:
            payload.update(message.extra)

        if message.message_type == SlackMessageType.EPHEMERAL:
            if not message.user:
                raise ValueError(
                    "slack ephemeral requires user")
            payload["user"] = message.user
            return self._api_call("chat.postEphemeral", payload)

        return self._api_call("chat.postMessage", payload)

    def send_text(self, channel: str, text: str,
                  thread_ts: Optional[str] = None) -> Dict[str, Any]:
        """
        Send a simple text message.

        Args:
            channel: Channel ID or name.
            text: Message text.
            thread_ts: Optional thread timestamp for replies.

        Returns:
            API response.
        """
        msg = SlackMessage(
            channel=channel,
            text=text,
            thread_ts=thread_ts,
            message_type=SlackMessageType.TEXT,
        )
        return self.send_message(msg)

    def send_blocks(self, channel: str, blocks: List[Dict[str, Any]],
                    fallback_text: str = "",
                    thread_ts: Optional[str] = None) -> Dict[str, Any]:
        """
        Send a Block Kit message.

        Args:
            channel: Channel ID or name.
            blocks: Block Kit blocks array.
            fallback_text: Fallback text for notifications.
            thread_ts: Optional thread timestamp.

        Returns:
            API response.
        """
        msg = SlackMessage(
            channel=channel,
            text=fallback_text,
            blocks=blocks,
            thread_ts=thread_ts,
            message_type=SlackMessageType.BLOCK_KIT,
        )
        return self.send_message(msg)

    def update_message(self, channel: str, ts: str,
                       text: str = "",
                       blocks: Optional[List[Dict[str, Any]]] = None
                       ) -> Dict[str, Any]:
        """
        Update an existing message.

        Args:
            channel: Channel ID.
            ts: Message timestamp.
            text: New text content.
            blocks: New blocks (optional).

        Returns:
            API response.
        """
        payload: Dict[str, Any] = {
            "channel": slk_channel_or_raise(channel),
            "ts": slk_ts_or_raise(ts),
            "text": slk_text_or_raise(
                text, "text", allow_empty=True),
        }
        if blocks is not None:
            payload["blocks"] = slk_list_or_raise(
                blocks, "blocks")
        return self._api_call("chat.update", payload)

    def delete_message(self, channel: str, ts: str) -> Dict[str, Any]:
        """
        Delete a message.

        Args:
            channel: Channel ID.
            ts: Message timestamp.

        Returns:
            API response.
        """
        return self._api_call("chat.delete", {
            "channel": slk_channel_or_raise(channel),
            "ts": slk_ts_or_raise(ts)})

    # ------------------------------------------------------------------
    # Message receiving / webhook handling
    # ------------------------------------------------------------------

    def verify_webhook_signature(self, body: str,
                                 signature: str,
                                 timestamp: str) -> bool:
        """
        Verify a Slack webhook request signature.

        Args:
            body: Raw request body string.
            signature: X-Slack-Signature header value.
            timestamp: X-Slack-Request-Timestamp header value.

        Returns:
            True if signature is valid.
        """
        if not self.config.webhook_secret:
            self._logger.warning("No webhook secret configured")
            return False

        # Prevent replay attacks - reject if older than 5 minutes
        if type(timestamp) is not str \
                or not timestamp.isascii() \
                or not timestamp.isdigit() \
                or (len(timestamp) > 1
                    and timestamp.startswith("0")):
            return False
        try:
            ts_int = int(timestamp)
            if abs(time.time() - ts_int) > 60 * 5:
                self._logger.warning("Webhook timestamp too old")
                return False
        except (ValueError, TypeError):
            return False

        if type(body) is not str or type(signature) is not str \
                or type(self.config.webhook_secret) is not str:
            return False
        sig_basestring = f"v0:{timestamp}:{body}"
        computed = "v0=" + hmac.new(
            self.config.webhook_secret.encode("utf-8"),
            sig_basestring.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # 非 ASCII 签名头 compare_digest(str) 会抛 TypeError，按字节比。
        return hmac.compare_digest(
            computed.encode("utf-8"), signature.encode("utf-8"))

    def parse_webhook_payload(self, payload: Dict[str, Any]
                              ) -> Optional[SlackMessage]:
        """
        Parse an incoming Slack webhook payload into a SlackMessage.

        Args:
            payload: Parsed JSON payload from Slack.

        Returns:
            SlackMessage if payload contains a message, else None.
        """
        if not isinstance(payload, dict):
            return None
        event = payload.get("event")
        if not isinstance(event, dict) \
                or event.get("type") != "message":
            return None
        try:
            channel = slk_channel_or_raise(
                event.get("channel"))
        except ValueError:
            return None
        return SlackMessage(
            channel=channel,
            text=slk_text_value(event.get("text")),
            user=slk_id_value(event.get("user")) or None,
            ts=slk_ts_value(event.get("ts")) or None,
            thread_ts=slk_ts_value(
                event.get("thread_ts")) or None,
            message_type=SlackMessageType.TEXT,
            extra={"event": slk_dict_value(event)},
        )

    def parse_interactive_payload(self, payload: Dict[str, Any]
                                  ) -> List[SlackInteractiveComponent]:
        """
        Parse interactive component actions from a Slack payload.

        Args:
            payload: Parsed payload from interactive action endpoint.

        Returns:
            List of SlackInteractiveComponent actions.
        """
        if not isinstance(payload, dict):
            return []
        actions = payload.get("actions")
        if not isinstance(actions, list):
            return []

        def _sub(key):
            value = payload.get(key)
            return value if isinstance(value, dict) else {}

        components: List[SlackInteractiveComponent] = []
        for action in actions[:100000]:
            if not isinstance(action, dict):
                continue
            comp = SlackInteractiveComponent(
                action_id=action.get("action_id", ""),
                block_id=action.get("block_id", ""),
                action_type=action.get("type", ""),
                value=action.get("value", ""),
                user_id=_sub("user").get("id", ""),
                channel_id=_sub("channel").get("id", ""),
                message_ts=_sub("message").get("ts", ""),
                team_id=_sub("team").get("id", ""),
                trigger_id=payload.get("trigger_id", ""),
                response_url=payload.get("response_url", ""),
                raw=payload,
            )
            if comp.action_id:
                components.append(comp)
                if len(components) >= 100:
                    break
        return components

    # ------------------------------------------------------------------
    # File uploads
    # ------------------------------------------------------------------

    def upload_file(self, channels: List[str],
                    file_content: bytes,
                    filename: str,
                    title: str = "",
                    initial_comment: str = "",
                    filetype: str = "auto") -> Dict[str, Any]:
        """
        Upload a file to Slack.

        Args:
            channels: List of channel IDs to share the file to.
            file_content: Raw file bytes.
            filename: Name of the file.
            title: File title.
            initial_comment: Comment to post with the file.
            filetype: File type hint (e.g., "python", "pdf", "png").

        Returns:
            API response with file info.
        """
        if not isinstance(file_content, (bytes, bytearray)) \
                or not file_content:
            raise ValueError("invalid slack file_content")
        payload: Dict[str, Any] = {
            "channels": ",".join(
                slk_items_or_raise(channels, "channels")),
            "filename": _slack_filename(filename),
            "title": slk_text_or_raise(
                title, "title", 512, allow_empty=True),
            "initial_comment": slk_text_or_raise(
                initial_comment, "initial_comment",
                allow_empty=True),
            "filetype": slk_id_or_raise(filetype, "filetype"),
        }
        # In a real implementation, this would use multipart/form-data
        return self._api_call(
            "files.upload", payload, http_method="POST")

    def get_file_info(self, file_id: str) -> Dict[str, Any]:
        """Get information about an uploaded file."""
        return self._api_call("files.info", {
            "file": slk_id_or_raise(file_id, "file id")})

    # ------------------------------------------------------------------
    # User lookup
    # ------------------------------------------------------------------

    def get_user_info(self, user_id: str) -> SlackUser:
        """
        Look up a user by ID.

        Args:
            user_id: Slack user ID (e.g., U123456).

        Returns:
            SlackUser object.

        Raises:
            IntegrationError: If user not found.
        """
        uid = slk_id_or_raise(user_id, "user id")
        result = self._api_call("users.info", {"user": uid})
        row = slk_user_row(result.get("user"))
        if row is None:
            raise self._handle_error(f"User not found: {uid}")
        return SlackUser(**row)

    def lookup_user_by_email(self, email: str) -> Optional[SlackUser]:
        """
        Look up a user by email address.

        Args:
            email: Email address to search for.

        Returns:
            SlackUser if found, None otherwise.
        """
        addr = crm_email_or_raise(email)
        try:
            result = self._api_call(
                "users.lookupByEmail", {"email": addr})
            row = slk_user_row(result.get("user"))
            if row is not None:
                return SlackUser(**row)
        except IntegrationError as e:
            if "users_not_found" in str(e):
                return None
            raise
        return None

    def list_users(self, limit: int = 100,
                   cursor: Optional[str] = None) -> Tuple[List[SlackUser], Optional[str]]:
        """
        List users in the workspace.

        Args:
            limit: Maximum number of users to return.
            cursor: Pagination cursor.

        Returns:
            Tuple of (list of SlackUser, next_cursor or None).
        """
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000)}
        cur = crm_cursor_or_none(cursor)
        if cur:
            params["cursor"] = cur
        result = self._api_call("users.list", params)
        members, next_cursor = slk_page(result, "members")
        users = []
        for member in members:
            row = slk_user_row(member)
            if row is not None:
                users.append(SlackUser(**row))
        return users, next_cursor

    # ------------------------------------------------------------------
    # Channel operations
    # ------------------------------------------------------------------

    def list_channels(self, channel_type: SlackChannelType = SlackChannelType.PUBLIC,
                      limit: int = 100,
                      cursor: Optional[str] = None
                      ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        List channels of a given type.

        Args:
            channel_type: Type of channels to list.
            limit: Max results per page.
            cursor: Pagination cursor.

        Returns:
            Tuple of (channels list, next_cursor).
        """
        ctype = slk_enum_or_raise(
            channel_type, SlackChannelType, "channel_type")
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 1000),
            "types": ctype.value,
        }
        cur = crm_cursor_or_none(cursor)
        if cur:
            params["cursor"] = cur
        result = self._api_call("conversations.list", params)
        return slk_page(result, "channels")

    def get_channel_history(self, channel: str, limit: int = 100,
                            oldest: Optional[str] = None,
                            latest: Optional[str] = None
                            ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get message history for a channel.

        Args:
            channel: Channel ID.
            limit: Number of messages to retrieve.
            oldest: Start of time range (ts).
            latest: End of time range (ts).

        Returns:
            Tuple of (messages list, next_cursor).
        """
        params: Dict[str, Any] = {
            "channel": slk_channel_or_raise(channel),
            "limit": crm_limit_or_raise(limit, 1000)}
        if oldest is not None:
            params["oldest"] = slk_ts_or_raise(
                oldest, "oldest")
        if latest is not None:
            params["latest"] = slk_ts_or_raise(
                latest, "latest")
        result = self._api_call(
            "conversations.history", params)
        return slk_page(result, "messages")

    # ------------------------------------------------------------------
    # Webhook support (incoming webhooks)
    # ------------------------------------------------------------------

    def register_webhook(self, name: str, url: str) -> None:
        """Register a named incoming webhook URL."""
        hook = slk_url_or_raise(url, "webhook url")
        self._webhook_urls[
            slk_id_or_raise(name, "webhook name")] = hook

    def send_via_webhook(self, webhook_name: str,
                         text: str = "",
                         blocks: Optional[List[Dict[str, Any]]] = None,
                         attachments: Optional[List[Dict[str, Any]]] = None
                         ) -> bool:
        """
        Send a message using an incoming webhook (no bot token needed).

        Args:
            webhook_name: Name of the registered webhook.
            text: Message text.
            blocks: Optional Block Kit blocks.
            attachments: Optional legacy attachments.

        Returns:
            True if send succeeded.
        """
        webhook_name = slk_id_or_raise(
            webhook_name, "webhook name")
        if webhook_name not in self._webhook_urls:
            raise self._handle_error(
                f"Unknown webhook: {webhook_name}. "
                f"Available: {list(self._webhook_urls.keys())}"
            )

        url = slk_url_or_raise(
            self._webhook_urls[webhook_name], "webhook url")
        payload: Dict[str, Any] = {"text": slk_text_or_raise(
            text, "text", allow_empty=True)}
        if blocks is not None:
            payload["blocks"] = slk_list_or_raise(
                blocks, "blocks")
        if attachments is not None:
            payload["attachments"] = slk_list_or_raise(
                attachments, "attachments")

        try:
            import urllib.request
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                body = resp.read(65536).decode("utf-8")
                success = resp.status == 200 and body == "ok"
                if not success:
                    self._logger.warning(
                        "Webhook send returned: %s", body,
                    )
                return success
        except Exception as e:
            raise self._handle_error(f"Webhook send failed: {e}")

    # ------------------------------------------------------------------
    # Internal API helpers
    # ------------------------------------------------------------------

    def _api_call(self, method: str,
                  params: Optional[Dict[str, Any]] = None,
                  http_method: str = "POST") -> Dict[str, Any]:
        """
        Make a Slack Web API call.

        Args:
            method: Slack API method (e.g., "chat.postMessage").
            params: Method parameters.
            http_method: HTTP method to use.

        Returns:
            Parsed JSON response.

        Raises:
            IntegrationError: On API errors.
            RateLimitError: On rate limit exceeded.
        """
        if type(method) is not str or not method \
                or not all(ch.islower() or ch == "."
                           for ch in method):
            raise ValueError("invalid slack method")
        self._check_rate_limit()
        self._mark_request()

        url = f"https://slack.com/api/{quote_segment(method)}"
        headers = {
            "Authorization": f"Bearer {self.config.access_token or self.config.api_key or ''}",
            "Content-Type": "application/json; charset=utf-8",
        }

        body = json.dumps(params or {})
        self._log_request(http_method, url, headers, body)

        try:
            import urllib.request
            data = body.encode("utf-8") if http_method == "POST" else None
            if http_method == "GET" and params:
                from urllib.parse import urlencode
                url = f"{url}?{urlencode(params)}"
                data = None

            req = urllib.request.Request(
                url, data=data, headers=headers, method=http_method,
            )
            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                raw = resp.read(16 * 1024 * 1024 + 1)
                self._log_response(
                    http_method, url, resp.status, "")
                try:
                    result = slk_json_loads(raw)
                except ValueError:
                    raise self._handle_error(
                        "Slack API returned invalid object",
                        status_code=resp.status) from None
                if result.get("ok") is not True:
                    error = slk_text_value(
                        result.get("error"), 256) \
                        or "unknown_error"
                    if error == "ratelimited":
                        retry_after = crm_retry_after(
                            resp.headers.get("Retry-After", 1))
                        retry_after = self._set_rate_limit_cooldown(retry_after)
                        raise RateLimitError(
                            f"Slack rate limited: retry after {retry_after}s",
                            retry_after=retry_after,
                            adapter_name=self.config.name,
                        )
                    raise self._handle_error(
                        f"Slack API error ({method}): {error}",
                        status_code=resp.status,
                    )

                return result

        except RateLimitError:
            raise
        except IntegrationError:
            raise
        except urllib.error.HTTPError as e:
            e.read(1024 * 1024)
            if e.code == 429:
                retry_after = crm_retry_after(
                    e.headers.get("Retry-After", 1))
                retry_after = self._set_rate_limit_cooldown(retry_after)
                raise RateLimitError(
                    f"Rate limited (HTTP 429): retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name,
                )
            raise self._handle_error(
                f"HTTP error {e.code}",
                status_code=e.code,
            )
        except Exception as e:
            raise self._handle_error(f"Request failed: {e}")
