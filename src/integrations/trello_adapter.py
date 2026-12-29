"""
Trello Integration Adapter for Jarvis AI OS.

Provides integration with Trello for boards, lists, cards,
card CRUD, checklists, labels, members, actions/activity, and webhooks.

adapter-check-c 20261228: 写面/读面形状判定归唯一权威
src/common/trello_value.py（登记 docs/ADAPTER-CHECK-C-20261228.md）。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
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
from src.common.atomic_value import strict_json_loads
from src.common.callback_value import (
    callback_timeout_or_default,
    webhook_url_or_none,
)
from src.common.integration_value import (
    config_int_or_default, credential_or_none,
)
from src.common.path_quote import quote_segment
from src.common.trello_value import (
    crm_retry_after, trello_base_url_or_raise,
    trello_body_or_raise, trello_bool_param, trello_bool_result,
    trello_bool_value,
    trello_choice_or_raise, trello_color_or_raise,
    trello_date_value,
    trello_dict_rows_value, trello_dict_value,
    trello_due_or_raise, trello_error_envelope,
    trello_extra_clean, trello_fields_or_raise,
    trello_id_list_or_raise, trello_id_list_value,
    trello_id_or_raise, trello_id_value, trello_int_value,
    trello_kwargs_or_raise, trello_limit_or_raise,
    trello_optional_id_or_raise, trello_optional_text_or_raise,
    trello_params_or_raise, trello_path_or_raise,
    trello_pos_or_raise,
    trello_pos_value, trello_rows, trello_squashed_key,
    trello_text_or_raise,
    trello_text_value, trello_url_or_raise, trello_url_value,
)

_MAX_RESPONSE = 16 * 1024 * 1024
_TOKEN_PATH = re.compile(r"/tokens/[^/]+")


class CardStatus(str, Enum):
    """Card status values."""
    OPEN = "open"
    CLOSED = "closed"
    ALL = "all"


class BoardFilter(str, Enum):
    """Board filter options."""
    ALL = "all"
    MEMBERS = "members"
    ORGS = "orgs"
    PUBLIC = "public"
    STARRED = "starred"
    CLOSED = "closed"
    OPEN = "open"


class ActionType(str, Enum):
    """Common Trello action types."""
    CREATE_CARD = "createCard"
    UPDATE_CARD = "updateCard"
    DELETE_CARD = "deleteCard"
    MOVE_CARD_TO_BOARD = "moveCardToBoard"
    MOVE_CARD_FROM_BOARD = "moveCardFromBoard"
    COMMENT_CARD = "commentCard"
    ADD_MEMBER_TO_CARD = "addMemberToCard"
    REMOVE_MEMBER_FROM_CARD = "removeMemberFromCard"
    ADD_ATTACHMENT_TO_CARD = "addAttachmentToCard"
    ADD_CHECKLIST_TO_CARD = "addChecklistToCard"
    UPDATE_CHECK_ITEM = "updateCheckItemStateOnCard"
    CREATE_LIST = "createList"
    UPDATE_LIST = "updateList"
    CREATE_BOARD = "createBoard"
    UPDATE_BOARD = "updateBoard"


@dataclass
class TrelloBoard:
    """Represents a Trello board."""
    id: str
    name: str
    description: str = ""
    url: str = ""
    short_url: str = ""
    closed: bool = False
    starred: bool = False
    id_organization: str = ""
    prefs: Dict[str, Any] = field(default_factory=dict)
    label_names: Dict[str, str] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloList:
    """Represents a Trello list (column on a board)."""
    id: str
    name: str
    id_board: str = ""
    pos: float = 0.0
    closed: bool = False
    subscribed: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloCard:
    """Represents a Trello card."""
    id: str
    name: str
    description: str = ""
    id_board: str = ""
    id_list: str = ""
    url: str = ""
    short_url: str = ""
    short_link: str = ""
    pos: float = 0.0
    closed: bool = False
    due: str = ""
    due_complete: bool = False
    id_labels: List[str] = field(default_factory=list)
    id_members: List[str] = field(default_factory=list)
    id_checklists: List[str] = field(default_factory=list)
    labels: List[Dict[str, Any]] = field(default_factory=list)
    date_last_activity: str = ""
    date_last_viewed: str = ""
    created_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloChecklist:
    """Represents a checklist on a card."""
    id: str
    name: str
    id_card: str = ""
    id_board: str = ""
    pos: int = 0
    check_items: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloCheckItem:
    """Represents a single checklist item."""
    id: str
    name: str
    state: str = "incomplete"
    id_checklist: str = ""
    pos: int = 0
    due: str = ""
    id_member: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloLabel:
    """Represents a Trello label."""
    id: str
    name: str
    color: str = ""
    id_board: str = ""
    uses: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloMember:
    """Represents a Trello member (user)."""
    id: str
    username: str
    full_name: str = ""
    initials: str = ""
    avatar_url: str = ""
    bio: str = ""
    url: str = ""
    member_type: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloAction:
    """Represents a Trello action/activity entry."""
    id: str
    type: str
    data: Dict[str, Any] = field(default_factory=dict)
    id_member_creator: str = ""
    member_creator: Dict[str, Any] = field(default_factory=dict)
    date: str = ""
    date_iso: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrelloWebhook:
    """Represents a Trello webhook."""
    id: str
    description: str
    callback_url: str
    id_model: str = ""
    active: bool = True
    consecutive_failures: int = 0
    first_consecutive_fail_date: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


class TrelloAdapter(BaseIntegrationAdapter):
    """
    Trello integration adapter for Jarvis AI OS.

    Supports Trello REST API v1 with boards, lists, cards,
    checklists, labels, members, actions, and webhooks.
    Uses API key + token authentication.
    """

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.API_KEY
        # adapter-check-c: evil/http base_url 此前照收，
        # key+token 以查询参数发任意主机。
        config.base_url = trello_base_url_or_raise(config.base_url)
        super().__init__(config)
        self._member_id: Optional[str] = None
        self._username: Optional[str] = None
        self._webhooks: Dict[str, str] = {}

    def _get_auth_params(self) -> Dict[str, str]:
        """Auth query params: 篡改容器凭据绝不 repr 进 URL。"""
        params: Dict[str, str] = {}
        key = credential_or_none(self.config.api_key, space=True)
        token = credential_or_none(
            self.config.access_token, space=True)
        if key:
            params["key"] = key
        if token:
            params["token"] = token
        return params

    def _require(self, entity: Any, what: str) -> Any:
        if not getattr(entity, "id", ""):
            raise self._handle_error(
                f"Request error: invalid Trello {what} response")
        return entity

    def _bool_call(self, method: str, path: str,
                   params: Optional[Dict[str, Any]] = None) -> bool:
        """删除/增删成员标签：错误信封绝不假成功。"""
        try:
            result = self._api_call(method, path, params=params)
        except Exception:
            return False
        return trello_bool_result(result)

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to Trello and validate credentials."""
        self._validate_credentials()
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Trello API...")
        try:
            member_data = self._api_call("GET", "members/me")
            member_id = trello_id_value(
                member_data.get("id")
                if isinstance(member_data, dict) else None)
            if not member_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Connection error: invalid Trello member response")
            self._member_id = member_id
            self._username = trello_text_value(
                member_data.get("username"), 255)
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Trello as %s", self._username)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(
                f"Connection error: {type(e).__name__}")

    _disconnect_label = 'Trello'
    _disconnect_resets = {"_member_id": None, "_username": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "member_id": trello_id_value(
                getattr(self, "_member_id", None)) or None,
            "username": trello_text_value(
                getattr(self, "_username", None), 255) or None,
        })

    _probe_args = ('GET', 'members/me')
    _probe_key = 'id'

    # ------------------------------------------------------------------
    # Boards
    # ------------------------------------------------------------------

    def list_boards(self,
                    filter_: BoardFilter = BoardFilter.ALL,
                    fields: Optional[List[str]] = None
                    ) -> List[TrelloBoard]:
        params: Dict[str, Any] = {
            "filter": trello_choice_or_raise(
                filter_, {f.value for f in BoardFilter}, "filter"),
        }
        judged_fields = trello_fields_or_raise(fields)
        if judged_fields:
            params["fields"] = ",".join(judged_fields)
        data = self._api_call(
            "GET", "members/me/boards", params=params)
        return [board for board in
                (self._parse_board(b) for b in trello_rows(data))
                if board.id]

    def get_board(self, board_id: str,
                  fields: Optional[List[str]] = None) -> TrelloBoard:
        judged_id = trello_id_or_raise(board_id, "board_id")
        params: Dict[str, Any] = {}
        judged_fields = trello_fields_or_raise(fields)
        if judged_fields:
            params["fields"] = ",".join(judged_fields)
        data = self._api_call(
            "GET", f"boards/{quote_segment(judged_id)}",
            params=params)
        return self._require(self._parse_board(data), "board")

    def create_board(self, name: str,
                     description: str = "",
                     default_lists: bool = True,
                     id_organization: str = "",
                     id_board_source: str = "",
                     permission_level: str = "private",
                     **kwargs: Any) -> TrelloBoard:
        params: Dict[str, Any] = {
            "name": trello_text_or_raise(name, "name"),
            "desc": trello_optional_text_or_raise(
                description, "description"),
            "defaultLists": trello_bool_param(
                default_lists, "default_lists"),
            "prefs_permissionLevel": trello_choice_or_raise(
                permission_level, {"private", "org", "public"},
                "permission_level"),
        }
        judged_org = trello_optional_id_or_raise(
            id_organization, "id_organization")
        if judged_org:
            params["idOrganization"] = judged_org
        judged_source = trello_optional_id_or_raise(
            id_board_source, "id_board_source")
        if judged_source:
            params["idBoardSource"] = judged_source
        params.update(trello_kwargs_or_raise(params, kwargs))
        data = self._api_call("POST", "boards", params=params)
        return self._require(self._parse_board(data), "board")

    def update_board(self, board_id: str, **kwargs: Any) -> TrelloBoard:
        judged_id = trello_id_or_raise(board_id, "board_id")
        params = self._update_params(kwargs)
        data = self._api_call(
            "PUT", f"boards/{quote_segment(judged_id)}",
            params=params)
        return self._require(self._parse_board(data), "board")

    def close_board(self, board_id: str) -> TrelloBoard:
        return self.update_board(board_id, closed=True)

    def reopen_board(self, board_id: str) -> TrelloBoard:
        return self.update_board(board_id, closed=False)

    def delete_board(self, board_id: str) -> bool:
        judged_id = trello_id_or_raise(board_id, "board_id")
        return self._bool_call(
            "DELETE", f"boards/{quote_segment(judged_id)}")

    def _update_params(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """update_* kwargs：已知键同口径判定，其余标量有界，
        approval_id/凭据键绝不进载荷，空更新拒绝假成功。"""
        extra = dict(kwargs)
        extra.pop("approval_id", None)
        if not extra:
            raise ValueError("invalid trello update: no fields")
        # trello-check: shadow spellings of known fields
        # (Closed/id_board/approvalId) rode as second payload
        # keys; desc+description are one field given twice.
        known = ("closed", "starred", "subscribed", "dueComplete",
                 "active", "name", "desc", "description",
                 "idBoard", "idList", "idOrganization", "idModel",
                 "idMember", "pos", "due", "color", "state",
                 "callbackURL", "prefs_permissionLevel")
        known_squashed = {trello_squashed_key(k) for k in known}
        seen_squashed = set()
        for key in extra:
            squashed = trello_squashed_key(key)
            if key not in known and (
                    squashed in known_squashed
                    or squashed == "approvalid"):
                raise ValueError("invalid trello update field")
            if squashed in seen_squashed:
                raise ValueError("trello field given twice")
            seen_squashed.add(squashed)
        if "desc" in extra and "description" in extra:
            raise ValueError("trello field given twice")
        params: Dict[str, Any] = {}
        for key in list(extra):
            value = extra.pop(key)
            if key in ("closed", "starred", "subscribed",
                       "dueComplete", "active"):
                params[key] = trello_bool_param(value, key)
            elif key in ("name", "desc", "description"):
                params[key] = trello_optional_text_or_raise(
                    value, key) if key != "name" else \
                    trello_text_or_raise(value, key)
            elif key in ("idBoard", "idList", "idOrganization",
                         "idModel", "idMember"):
                params[key] = trello_id_or_raise(value, key)
            elif key == "pos":
                params[key] = trello_pos_or_raise(value)
            elif key == "due":
                params[key] = trello_due_or_raise(value)
            elif key == "color":
                params[key] = trello_color_or_raise(value)
            elif key == "state":
                params[key] = trello_choice_or_raise(
                    value, {"complete", "incomplete"}, "state")
            elif key == "callbackURL":
                params[key] = trello_url_or_raise(value, key)
            elif key == "prefs_permissionLevel":
                params[key] = trello_choice_or_raise(
                    value, {"private", "org", "public"}, key)
            else:
                extra[key] = value
        params.update(trello_kwargs_or_raise(params, extra))
        return params

    # ------------------------------------------------------------------
    # Lists
    # ------------------------------------------------------------------

    def list_lists(self, board_id: str,
                   cards: str = "none",
                   filter_: str = "open") -> List[TrelloList]:
        judged_id = trello_id_or_raise(board_id, "board_id")
        params = {
            "cards": trello_choice_or_raise(
                cards, {"none", "open", "closed", "all"}, "cards"),
            "filter": trello_choice_or_raise(
                filter_, {"all", "closed", "open"}, "filter"),
        }
        data = self._api_call(
            "GET", f"boards/{quote_segment(judged_id)}/lists",
            params=params)
        return [item for item in
                (self._parse_list(x) for x in trello_rows(data))
                if item.id]

    def get_list(self, list_id: str) -> TrelloList:
        judged_id = trello_id_or_raise(list_id, "list_id")
        data = self._api_call(
            "GET", f"lists/{quote_segment(judged_id)}")
        return self._require(self._parse_list(data), "list")

    def create_list(self, board_id: str, name: str,
                    pos: str = "bottom") -> TrelloList:
        params = {
            "name": trello_text_or_raise(name, "name"),
            "idBoard": trello_id_or_raise(board_id, "board_id"),
            "pos": trello_pos_or_raise(pos),
        }
        data = self._api_call("POST", "lists", params=params)
        return self._require(self._parse_list(data), "list")

    def update_list(self, list_id: str, **kwargs: Any) -> TrelloList:
        judged_id = trello_id_or_raise(list_id, "list_id")
        data = self._api_call(
            "PUT", f"lists/{quote_segment(judged_id)}",
            params=self._update_params(kwargs))
        return self._require(self._parse_list(data), "list")

    def archive_list(self, list_id: str) -> TrelloList:
        return self.update_list(list_id, closed=True)

    def move_list_to_board(self, list_id: str,
                           board_id: str) -> TrelloList:
        judged_list = trello_id_or_raise(list_id, "list_id")
        judged_board = trello_id_or_raise(board_id, "board_id")
        data = self._api_call(
            "PUT", f"lists/{quote_segment(judged_list)}/idBoard",
            params={"value": judged_board})
        return self._require(self._parse_list(data), "list")

    # ------------------------------------------------------------------
    # Cards
    # ------------------------------------------------------------------

    def list_cards(self, board_id: Optional[str] = None,
                   list_id: Optional[str] = None,
                   filter_: CardStatus = CardStatus.OPEN,
                   fields: Optional[List[str]] = None,
                   limit: int = 50
                   ) -> List[TrelloCard]:
        judged_board = trello_optional_id_or_raise(
            board_id, "board_id")
        judged_list = trello_optional_id_or_raise(list_id, "list_id")
        if bool(judged_board) == bool(judged_list):
            raise ValueError(
                "exactly one of board_id or list_id must be provided")
        params: Dict[str, Any] = {
            "filter": trello_choice_or_raise(
                filter_, {f.value for f in CardStatus}, "filter"),
            "limit": trello_limit_or_raise(limit),
        }
        judged_fields = trello_fields_or_raise(fields)
        if judged_fields:
            params["fields"] = ",".join(judged_fields)
        if judged_list:
            data = self._api_call(
                "GET",
                f"lists/{quote_segment(judged_list)}/cards",
                params=params)
        else:
            data = self._api_call(
                "GET",
                f"boards/{quote_segment(judged_board)}/cards",
                params=params)
        return [card for card in
                (self._parse_card(c) for c in trello_rows(data))
                if card.id]

    def get_card(self, card_id: str,
                 fields: Optional[List[str]] = None) -> TrelloCard:
        judged_id = trello_id_or_raise(card_id, "card_id")
        params: Dict[str, Any] = {}
        judged_fields = trello_fields_or_raise(fields)
        if judged_fields:
            params["fields"] = ",".join(judged_fields)
        data = self._api_call(
            "GET", f"cards/{quote_segment(judged_id)}",
            params=params)
        return self._require(self._parse_card(data), "card")

    def create_card(self, list_id: str,
                    name: str,
                    description: str = "",
                    pos: str = "bottom",
                    due: Optional[str] = None,
                    id_members: Optional[List[str]] = None,
                    id_labels: Optional[List[str]] = None,
                    id_card_source: str = "",
                    url_source: str = "",
                    **kwargs: Any) -> TrelloCard:
        params: Dict[str, Any] = {
            "idList": trello_id_or_raise(list_id, "list_id"),
            "name": trello_text_or_raise(name, "name"),
            "desc": trello_optional_text_or_raise(
                description, "description"),
            "pos": trello_pos_or_raise(pos),
        }
        if due is not None:
            params["due"] = trello_due_or_raise(due)
        members = trello_id_list_or_raise(id_members, "id_members")
        if members:
            params["idMembers"] = ",".join(members)
        labels = trello_id_list_or_raise(id_labels, "id_labels")
        if labels:
            params["idLabels"] = ",".join(labels)
        judged_source = trello_optional_id_or_raise(
            id_card_source, "id_card_source")
        if judged_source:
            params["idCardSource"] = judged_source
        if url_source:
            params["urlSource"] = trello_url_or_raise(
                url_source, "url_source")
        params.update(trello_kwargs_or_raise(params, kwargs))
        data = self._api_call("POST", "cards", params=params)
        return self._require(self._parse_card(data), "card")

    def update_card(self, card_id: str, **kwargs: Any) -> TrelloCard:
        judged_id = trello_id_or_raise(card_id, "card_id")
        data = self._api_call(
            "PUT", f"cards/{quote_segment(judged_id)}",
            params=self._update_params(kwargs))
        return self._require(self._parse_card(data), "card")

    def move_card(self, card_id: str,
                  list_id: Optional[str] = None,
                  board_id: Optional[str] = None,
                  pos: Optional[str] = None) -> TrelloCard:
        params: Dict[str, Any] = {}
        judged_list = trello_optional_id_or_raise(list_id, "list_id")
        if judged_list:
            params["idList"] = judged_list
        judged_board = trello_optional_id_or_raise(
            board_id, "board_id")
        if judged_board:
            params["idBoard"] = judged_board
        if pos is not None:
            params["pos"] = trello_pos_or_raise(pos)
        if not params:
            raise ValueError(
                "move_card requires list_id, board_id, or pos")
        return self.update_card(card_id, **params)

    def archive_card(self, card_id: str) -> TrelloCard:
        return self.update_card(card_id, closed=True)

    def unarchive_card(self, card_id: str) -> TrelloCard:
        return self.update_card(card_id, closed=False)

    def delete_card(self, card_id: str) -> bool:
        judged_id = trello_id_or_raise(card_id, "card_id")
        return self._bool_call(
            "DELETE", f"cards/{quote_segment(judged_id)}")

    def add_card_comment(self, card_id: str,
                         text: str) -> Dict[str, Any]:
        judged_id = trello_id_or_raise(card_id, "card_id")
        judged_text = trello_text_or_raise(
            text, "text", 100_000, multiline=True)
        data = self._api_call(
            "POST",
            f"cards/{quote_segment(judged_id)}/actions/comments",
            params={"text": judged_text})
        cleaned = trello_extra_clean(data)
        if not trello_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Request error: invalid Trello comment response")
        return cleaned

    def add_card_attachment(self, card_id: str,
                            url: str = "",
                            name: str = "",
                            file_content: Optional[bytes] = None,
                            mime_type: str = "") -> Dict[str, Any]:
        judged_id = trello_id_or_raise(card_id, "card_id")
        # adapter-check-c: file_content 此前静默忽略假成功。
        if file_content is not None:
            raise ValueError(
                "trello file attachment upload is not supported; "
                "pass a public url instead")
        if mime_type:
            trello_text_or_raise(mime_type, "mime_type", 128)
            raise ValueError(
                "trello mime_type requires file upload, "
                "which is not supported")
        params: Dict[str, Any] = {
            "url": trello_url_or_raise(url, "url"),
        }
        judged_name = trello_optional_text_or_raise(name, "name")
        if judged_name:
            params["name"] = judged_name
        data = self._api_call(
            "POST",
            f"cards/{quote_segment(judged_id)}/attachments",
            params=params)
        cleaned = trello_extra_clean(data)
        if "url" in cleaned:
            cleaned["url"] = trello_url_value(cleaned["url"])
        if not trello_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Request error: invalid Trello attachment response")
        return cleaned

    def list_card_attachments(self, card_id: str) -> List[Dict[str, Any]]:
        judged_id = trello_id_or_raise(card_id, "card_id")
        data = self._api_call(
            "GET",
            f"cards/{quote_segment(judged_id)}/attachments")
        return trello_dict_rows_value(data)

    # ------------------------------------------------------------------
    # Checklists
    # ------------------------------------------------------------------

    def list_checklists(self, card_id: str) -> List[TrelloChecklist]:
        judged_id = trello_id_or_raise(card_id, "card_id")
        data = self._api_call(
            "GET",
            f"cards/{quote_segment(judged_id)}/checklists")
        return [item for item in
                (self._parse_checklist(x)
                 for x in trello_rows(data)) if item.id]

    def get_checklist(self, checklist_id: str) -> TrelloChecklist:
        judged_id = trello_id_or_raise(checklist_id, "checklist_id")
        data = self._api_call(
            "GET", f"checklists/{quote_segment(judged_id)}")
        return self._require(
            self._parse_checklist(data), "checklist")

    def create_checklist(self, card_id: str, name: str,
                         id_checklist_source: str = "",
                         pos: str = "bottom") -> TrelloChecklist:
        params: Dict[str, Any] = {
            "idCard": trello_id_or_raise(card_id, "card_id"),
            "name": trello_text_or_raise(name, "name"),
            "pos": trello_pos_or_raise(pos),
        }
        judged_source = trello_optional_id_or_raise(
            id_checklist_source, "id_checklist_source")
        if judged_source:
            params["idChecklistSource"] = judged_source
        data = self._api_call("POST", "checklists", params=params)
        return self._require(
            self._parse_checklist(data), "checklist")

    def update_checklist(self, checklist_id: str,
                         **kwargs: Any) -> TrelloChecklist:
        judged_id = trello_id_or_raise(checklist_id, "checklist_id")
        data = self._api_call(
            "PUT", f"checklists/{quote_segment(judged_id)}",
            params=self._update_params(kwargs))
        return self._require(
            self._parse_checklist(data), "checklist")

    def delete_checklist(self, checklist_id: str) -> bool:
        judged_id = trello_id_or_raise(checklist_id, "checklist_id")
        return self._bool_call(
            "DELETE", f"checklists/{quote_segment(judged_id)}")

    def add_check_item(self, checklist_id: str, name: str,
                       pos: str = "bottom",
                       checked: bool = False,
                       due: Optional[str] = None) -> Dict[str, Any]:
        judged_id = trello_id_or_raise(checklist_id, "checklist_id")
        params: Dict[str, Any] = {
            "name": trello_text_or_raise(name, "name"),
            "pos": trello_pos_or_raise(pos),
            "checked": trello_bool_param(checked, "checked"),
        }
        if due is not None:
            params["due"] = trello_due_or_raise(due)
        data = self._api_call(
            "POST",
            f"checklists/{quote_segment(judged_id)}/checkItems",
            params=params)
        cleaned = trello_extra_clean(data)
        if not trello_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Request error: invalid Trello check item response")
        return cleaned

    def update_check_item(self, card_id: str,
                          check_item_id: str,
                          **kwargs: Any) -> Dict[str, Any]:
        judged_card = trello_id_or_raise(card_id, "card_id")
        judged_item = trello_id_or_raise(
            check_item_id, "check_item_id")
        data = self._api_call(
            "PUT",
            f"cards/{quote_segment(judged_card)}"
            f"/checkItem/{quote_segment(judged_item)}",
            params=self._update_params(kwargs))
        cleaned = trello_extra_clean(data)
        if not trello_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Request error: invalid Trello check item response")
        return cleaned

    def set_check_item_state(self, card_id: str,
                             check_item_id: str,
                             complete: bool = True) -> Dict[str, Any]:
        judged = trello_bool_param(complete, "complete")
        state = "complete" if judged == "true" else "incomplete"
        return self.update_check_item(
            card_id, check_item_id, state=state)

    def delete_check_item(self, checklist_id: str,
                          check_item_id: str) -> bool:
        judged_list = trello_id_or_raise(
            checklist_id, "checklist_id")
        judged_item = trello_id_or_raise(
            check_item_id, "check_item_id")
        return self._bool_call(
            "DELETE",
            f"checklists/{quote_segment(judged_list)}"
            f"/checkItems/{quote_segment(judged_item)}")

    # ------------------------------------------------------------------
    # Labels
    # ------------------------------------------------------------------

    def list_labels(self, board_id: str) -> List[TrelloLabel]:
        judged_id = trello_id_or_raise(board_id, "board_id")
        data = self._api_call(
            "GET", f"boards/{quote_segment(judged_id)}/labels")
        return [item for item in
                (self._parse_label(x) for x in trello_rows(data))
                if item.id]

    def get_label(self, label_id: str) -> TrelloLabel:
        judged_id = trello_id_or_raise(label_id, "label_id")
        data = self._api_call(
            "GET", f"labels/{quote_segment(judged_id)}")
        return self._require(self._parse_label(data), "label")

    def create_label(self, board_id: str, name: str,
                     color: str = "") -> TrelloLabel:
        params = {
            "idBoard": trello_id_or_raise(board_id, "board_id"),
            "name": trello_optional_text_or_raise(name, "name"),
            "color": trello_color_or_raise(color),
        }
        data = self._api_call("POST", "labels", params=params)
        return self._require(self._parse_label(data), "label")

    def update_label(self, label_id: str, **kwargs: Any) -> TrelloLabel:
        judged_id = trello_id_or_raise(label_id, "label_id")
        data = self._api_call(
            "PUT", f"labels/{quote_segment(judged_id)}",
            params=self._update_params(kwargs))
        return self._require(self._parse_label(data), "label")

    def delete_label(self, label_id: str) -> bool:
        judged_id = trello_id_or_raise(label_id, "label_id")
        return self._bool_call(
            "DELETE", f"labels/{quote_segment(judged_id)}")

    def add_label_to_card(self, card_id: str, label_id: str) -> bool:
        judged_card = trello_id_or_raise(card_id, "card_id")
        judged_label = trello_id_or_raise(label_id, "label_id")
        return self._bool_call(
            "POST",
            f"cards/{quote_segment(judged_card)}/idLabels",
            params={"value": judged_label})

    def remove_label_from_card(self, card_id: str,
                               label_id: str) -> bool:
        judged_card = trello_id_or_raise(card_id, "card_id")
        judged_label = trello_id_or_raise(label_id, "label_id")
        return self._bool_call(
            "DELETE",
            f"cards/{quote_segment(judged_card)}"
            f"/idLabels/{quote_segment(judged_label)}")

    # ------------------------------------------------------------------
    # Members
    # ------------------------------------------------------------------

    def get_member(self, member_id: str,
                   fields: Optional[List[str]] = None) -> TrelloMember:
        judged_id = trello_id_or_raise(member_id, "member_id")
        params: Dict[str, Any] = {}
        judged_fields = trello_fields_or_raise(fields)
        if judged_fields:
            params["fields"] = ",".join(judged_fields)
        data = self._api_call(
            "GET", f"members/{quote_segment(judged_id)}",
            params=params)
        return self._require(self._parse_member(data), "member")

    def get_current_member(self) -> TrelloMember:
        data = self._api_call("GET", "members/me")
        return self._require(self._parse_member(data), "member")

    def list_board_members(self, board_id: str) -> List[TrelloMember]:
        judged_id = trello_id_or_raise(board_id, "board_id")
        data = self._api_call(
            "GET", f"boards/{quote_segment(judged_id)}/members")
        return [item for item in
                (self._parse_member(x) for x in trello_rows(data))
                if item.id]

    def list_card_members(self, card_id: str) -> List[TrelloMember]:
        judged_id = trello_id_or_raise(card_id, "card_id")
        data = self._api_call(
            "GET", f"cards/{quote_segment(judged_id)}/members")
        return [item for item in
                (self._parse_member(x) for x in trello_rows(data))
                if item.id]

    def add_member_to_board(self, board_id: str,
                            member_id: str,
                            type_: str = "normal") -> Dict[str, Any]:
        judged_board = trello_id_or_raise(board_id, "board_id")
        judged_member = trello_id_or_raise(member_id, "member_id")
        judged_type = trello_choice_or_raise(
            type_, {"normal", "admin", "observer"}, "type")
        data = self._api_call(
            "PUT",
            f"boards/{quote_segment(judged_board)}"
            f"/members/{quote_segment(judged_member)}",
            params={"type": judged_type})
        cleaned = trello_extra_clean(data)
        if not trello_id_value(cleaned.get("id")):
            raise self._handle_error(
                "Request error: invalid Trello board response")
        return cleaned

    def remove_member_from_board(self, board_id: str,
                                 member_id: str) -> bool:
        judged_board = trello_id_or_raise(board_id, "board_id")
        judged_member = trello_id_or_raise(member_id, "member_id")
        return self._bool_call(
            "DELETE",
            f"boards/{quote_segment(judged_board)}"
            f"/members/{quote_segment(judged_member)}")

    def add_member_to_card(self, card_id: str,
                           member_id: str) -> bool:
        judged_card = trello_id_or_raise(card_id, "card_id")
        judged_member = trello_id_or_raise(member_id, "member_id")
        return self._bool_call(
            "POST",
            f"cards/{quote_segment(judged_card)}/idMembers",
            params={"value": judged_member})

    def remove_member_from_card(self, card_id: str,
                                member_id: str) -> bool:
        judged_card = trello_id_or_raise(card_id, "card_id")
        judged_member = trello_id_or_raise(member_id, "member_id")
        return self._bool_call(
            "DELETE",
            f"cards/{quote_segment(judged_card)}"
            f"/idMembers/{quote_segment(judged_member)}")

    # ------------------------------------------------------------------
    # Actions / Activity
    # ------------------------------------------------------------------

    def list_actions(self, board_id: Optional[str] = None,
                     card_id: Optional[str] = None,
                     list_id: Optional[str] = None,
                     member_id: Optional[str] = None,
                     filter_types: Optional[List[str]] = None,
                     limit: int = 50,
                     before: Optional[str] = None,
                     since: Optional[str] = None,
                     ) -> List[TrelloAction]:
        scopes = {
            "boards": trello_optional_id_or_raise(
                board_id, "board_id"),
            "cards": trello_optional_id_or_raise(card_id, "card_id"),
            "lists": trello_optional_id_or_raise(list_id, "list_id"),
            "members": trello_optional_id_or_raise(
                member_id, "member_id"),
        }
        chosen = [(k, v) for k, v in scopes.items() if v]
        if len(chosen) != 1:
            raise ValueError(
                "exactly one of board_id, card_id, list_id, "
                "or member_id required")
        params: Dict[str, Any] = {
            "limit": trello_limit_or_raise(limit)}
        if filter_types is not None:
            types = filter_types
            if type(types) is str:
                types = [types]
            if type(types) not in (list, tuple) \
                    or not 1 <= len(types) <= 100:
                raise ValueError("invalid trello filter_types")
            judged_types = []
            for item in types:
                if isinstance(item, ActionType):
                    item = item.value
                text = trello_text_or_raise(
                    item, "filter_types", 128)
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,127}",
                                    text):
                    raise ValueError(
                        "invalid trello filter_types")
                if text not in judged_types:
                    judged_types.append(text)
            params["filter"] = ",".join(judged_types)
        if before is not None:
            params["before"] = trello_due_or_raise(before, "before")
        if since is not None:
            params["since"] = trello_due_or_raise(since, "since")
        kind, judged_id = chosen[0]
        data = self._api_call(
            "GET",
            f"{quote_segment(kind)}/{quote_segment(judged_id)}/actions",
            params=params)
        return [item for item in
                (self._parse_action(x) for x in trello_rows(data))
                if item.id]

    def get_action(self, action_id: str) -> TrelloAction:
        judged_id = trello_id_or_raise(action_id, "action_id")
        data = self._api_call(
            "GET", f"actions/{quote_segment(judged_id)}")
        return self._require(self._parse_action(data), "action")

    # ------------------------------------------------------------------
    # Webhooks
    # ------------------------------------------------------------------

    def list_webhooks(self) -> List[TrelloWebhook]:
        token = credential_or_none(
            self.config.access_token, space=True)
        if not token:
            raise self._handle_error(
                "Request error: missing credential")
        data = self._api_call(
            "GET", f"tokens/{quote_segment(token)}/webhooks")
        return [item for item in
                (self._parse_webhook(x) for x in trello_rows(data))
                if item.id and item.callback_url]

    def create_webhook(self, callback_url: str,
                       id_model: str,
                       description: str = "") -> TrelloWebhook:
        judged_url = webhook_url_or_none(callback_url)
        if judged_url is None:
            raise ValueError("invalid trello callback_url")
        params = {
            "callbackURL": judged_url,
            "idModel": trello_id_or_raise(id_model, "id_model"),
            "description": trello_optional_text_or_raise(
                description, "description", 1024),
        }
        data = self._api_call("POST", "webhooks", params=params)
        return self._require(self._parse_webhook(data), "webhook")

    def get_webhook(self, webhook_id: str) -> TrelloWebhook:
        judged_id = trello_id_or_raise(webhook_id, "webhook_id")
        data = self._api_call(
            "GET", f"webhooks/{quote_segment(judged_id)}")
        return self._require(self._parse_webhook(data), "webhook")

    def update_webhook(self, webhook_id: str,
                       **kwargs: Any) -> TrelloWebhook:
        judged_id = trello_id_or_raise(webhook_id, "webhook_id")
        data = self._api_call(
            "PUT", f"webhooks/{quote_segment(judged_id)}",
            params=self._update_params(kwargs))
        return self._require(self._parse_webhook(data), "webhook")

    def delete_webhook(self, webhook_id: str) -> bool:
        judged_id = trello_id_or_raise(webhook_id, "webhook_id")
        return self._bool_call(
            "DELETE", f"webhooks/{quote_segment(judged_id)}")

    def verify_webhook_callback(self, callback_url: str) -> bool:
        """HEAD callback: only HTTP 200 verifies, never fake True."""
        judged_url = webhook_url_or_none(callback_url)
        if judged_url is None:
            return False
        try:
            import urllib.request

            timeout = callback_timeout_or_default(
                getattr(self.config, "timeout", None))
            req = urllib.request.Request(judged_url, method="HEAD")
            with credential_safe_urlopen(
                    req, timeout=timeout) as resp:
                return resp.status == 200
        except Exception as exc:  # noqa: BLE001
            self._logger.warning(
                "Webhook callback verification failed: %s",
                type(exc).__name__)
            return False

    def verify_webhook_signature(self, body: str,
                                 signature: str,
                                 callback_url: str) -> bool:
        """HMAC-SHA1(body + callback_url) with the app secret.

        adapter-check-c: api_key 此前冒充 webhook secret 验签，
        巨 body/signature/垃圾 callback 照算。只认
        webhook_secret，有界 exact 文字。
        """
        if type(body) is not str or len(body) > 1_000_000 \
                or type(signature) is not str \
                or not signature or len(signature) > 512 \
                or type(callback_url) is not str \
                or webhook_url_or_none(callback_url) is None:
            return False
        secret = credential_or_none(
            getattr(self.config, "webhook_secret", None),
            space=True)
        if not secret:
            return False
        import base64
        content = body + callback_url
        computed = hmac.new(
            secret.encode("utf-8"),
            content.encode("utf-8"),
            hashlib.sha1,
        ).digest()
        computed_b64 = base64.b64encode(computed).decode("utf-8")
        return hmac.compare_digest(
            computed_b64.encode("utf-8"),
            signature.encode("utf-8"))

    # ------------------------------------------------------------------
    # Parsing helpers（读面判定归 trello_value）
    # ------------------------------------------------------------------

    def _parse_board(self, data: Any) -> TrelloBoard:
        if type(data) is not dict:
            data = {}
        label_names = {}
        raw_labels = data.get("labelNames")
        if type(raw_labels) is dict:
            for key, value in list(raw_labels.items())[:100]:
                judged_key = trello_text_value(key, 64)
                if judged_key:
                    label_names[judged_key] = trello_text_value(
                        value, 255)
        return TrelloBoard(
            id=trello_id_value(data.get("id")),
            name=trello_text_value(data.get("name")),
            description=trello_text_value(
                data.get("desc"), 100_000),
            url=trello_url_value(data.get("url")),
            short_url=trello_url_value(data.get("shortUrl")),
            closed=trello_bool_value(data.get("closed")),
            starred=trello_bool_value(data.get("starred")),
            id_organization=trello_id_value(
                data.get("idOrganization")),
            prefs=trello_extra_clean(
                trello_dict_value(data, "prefs")),
            label_names=label_names,
            extra=trello_extra_clean(data),
        )

    def _parse_list(self, data: Any) -> TrelloList:
        if type(data) is not dict:
            data = {}
        return TrelloList(
            id=trello_id_value(data.get("id")),
            name=trello_text_value(data.get("name")),
            id_board=trello_id_value(data.get("idBoard")),
            pos=trello_pos_value(data.get("pos")),
            closed=trello_bool_value(data.get("closed")),
            subscribed=trello_bool_value(data.get("subscribed")),
            extra=trello_extra_clean(data),
        )

    def _parse_card(self, data: Any) -> TrelloCard:
        if type(data) is not dict:
            data = {}
        due = trello_text_value(data.get("due"), 64)
        try:
            due = trello_due_or_raise(due) if due else ""
        except ValueError:
            due = ""
        return TrelloCard(
            id=trello_id_value(data.get("id")),
            name=trello_text_value(data.get("name")),
            description=trello_text_value(
                data.get("desc"), 100_000),
            id_board=trello_id_value(data.get("idBoard")),
            id_list=trello_id_value(data.get("idList")),
            url=trello_url_value(data.get("url")),
            short_url=trello_url_value(data.get("shortUrl")),
            short_link=trello_id_value(data.get("shortLink")),
            pos=trello_pos_value(data.get("pos")),
            closed=trello_bool_value(data.get("closed")),
            due=due,
            due_complete=trello_bool_value(
                data.get("dueComplete")),
            id_labels=trello_id_list_value(data.get("idLabels")),
            id_members=trello_id_list_value(data.get("idMembers")),
            id_checklists=trello_id_list_value(
                data.get("idChecklists")),
            labels=trello_dict_rows_value(data.get("labels")),
            date_last_activity=trello_date_value(
                data.get("dateLastActivity")),
            date_last_viewed=trello_date_value(
                data.get("dateLastView")),
            extra=trello_extra_clean(data),
        )

    def _parse_checklist(self, data: Any) -> TrelloChecklist:
        if type(data) is not dict:
            data = {}
        return TrelloChecklist(
            id=trello_id_value(data.get("id")),
            name=trello_text_value(data.get("name")),
            id_card=trello_id_value(data.get("idCard")),
            id_board=trello_id_value(data.get("idBoard")),
            pos=trello_int_value(data.get("pos")),
            check_items=trello_dict_rows_value(
                data.get("checkItems")),
            extra=trello_extra_clean(data),
        )

    def _parse_label(self, data: Any) -> TrelloLabel:
        if type(data) is not dict:
            data = {}
        color = data.get("color")
        try:
            judged_color = trello_color_or_raise(color)
        except ValueError:
            judged_color = ""
        return TrelloLabel(
            id=trello_id_value(data.get("id")),
            name=trello_text_value(data.get("name")),
            color=judged_color,
            id_board=trello_id_value(data.get("idBoard")),
            uses=max(0, trello_int_value(data.get("uses"))),
            extra=trello_extra_clean(data),
        )

    def _parse_member(self, data: Any) -> TrelloMember:
        if type(data) is not dict:
            data = {}
        return TrelloMember(
            id=trello_id_value(data.get("id")),
            username=trello_text_value(data.get("username"), 255),
            full_name=trello_text_value(data.get("fullName"), 255),
            initials=trello_text_value(data.get("initials"), 16),
            avatar_url=trello_url_value(data.get("avatarUrl")),
            bio=trello_text_value(data.get("bio"), 100_000),
            url=trello_url_value(data.get("url")),
            member_type=trello_text_value(
                data.get("memberType"), 64),
            extra=trello_extra_clean(data),
        )

    def _parse_action(self, data: Any) -> TrelloAction:
        if type(data) is not dict:
            data = {}
        date = trello_date_value(data.get("date"))
        return TrelloAction(
            id=trello_id_value(data.get("id")),
            type=trello_text_value(data.get("type"), 128),
            data=trello_extra_clean(
                trello_dict_value(data, "data")),
            id_member_creator=trello_id_value(
                data.get("idMemberCreator")),
            member_creator=trello_extra_clean(
                trello_dict_value(data, "memberCreator")),
            date=date,
            date_iso=date,
            extra=trello_extra_clean(data),
        )

    def _parse_webhook(self, data: Any) -> TrelloWebhook:
        if type(data) is not dict:
            data = {}
        return TrelloWebhook(
            id=trello_id_value(data.get("id")),
            description=trello_text_value(
                data.get("description")),
            callback_url=trello_url_value(data.get("callbackURL")),
            id_model=trello_id_value(data.get("idModel")),
            active=trello_bool_value(data.get("active")),
            consecutive_failures=max(0, trello_int_value(
                data.get("consecutiveFailures"))),
            first_consecutive_fail_date=trello_date_value(
                data.get("firstConsecutiveFailDate")),
            extra=trello_extra_clean(data),
        )

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]]) -> Any:
        """Execute a single Trello API request."""
        if type(method) is not str or method not in (
                "GET", "POST", "PUT", "DELETE"):
            raise ValueError("invalid trello http_method")
        path = trello_path_or_raise(path)
        # adapter-check-c: params 容器 secret 此前 repr 进 URL、
        # key/token 可被 params 覆盖、篡改 base_url/凭据照发。
        judged_params = trello_params_or_raise(params)
        judged_body = trello_body_or_raise(json_body)
        self.config.base_url = trello_base_url_or_raise(
            self.config.base_url)
        self._check_rate_limit()
        auth_params = self._get_auth_params()
        if set(auth_params) != {"key", "token"}:
            raise self._handle_error(
                "Request error: missing credential")
        self._mark_request()

        all_params = dict(judged_params)
        all_params.update(auth_params)
        url = self._build_url(path)
        # list_webhooks 路径含 token，日志绝不原样。
        safe_url = _TOKEN_PATH.sub("/tokens/***", url)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }
        body_str = json.dumps(judged_body) \
            if judged_body is not None else ""
        self._log_request(
            method, safe_url, headers, body_str or None)

        try:
            import urllib.error
            import urllib.request
            from urllib.parse import urlencode

            full_url = f"{url}?{urlencode(all_params)}"
            data = body_str.encode("utf-8") \
                if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers,
                method=method)
            with credential_safe_urlopen(
                    req, timeout=config_int_or_default(
                        self.config.timeout, 30, 1, 3600)) as resp:
                raw = resp.read(_MAX_RESPONSE + 1)
                if len(raw) > _MAX_RESPONSE:
                    raise self._handle_error(
                        "Request error: response too large")
                resp_body = raw.decode("utf-8")
                self._log_response(
                    method, safe_url, resp.status, resp_body)
                if resp.status == 204 or not resp_body.strip():
                    return {}
                # 重复键 last-wins 换 id、NaN 照收、错误信封
                # 读假成功，此前全照过。Trello 合法应答可为
                # 裸列表/标量，只拒畸形 JSON 与错误信封。
                ok, parsed = strict_json_loads(resp_body)
                if not ok:
                    raise self._handle_error(
                        "Request error: invalid response")
                if trello_error_envelope(parsed):
                    raise self._handle_error(
                        "Request error: trello error response")
                return parsed
        except urllib.error.HTTPError as e:
            raw = e.read(_MAX_RESPONSE + 1)
            resp_body = raw[:_MAX_RESPONSE].decode(
                "utf-8", errors="replace")
            self._log_response(method, safe_url, e.code, resp_body)
            if e.code == 429:
                hits = trello_int_value(
                    getattr(self, "_rate_limit_hits", 0))
                self._rate_limit_hits = max(0, hits) + 1
                retry = e.headers.get("Retry-After") \
                    if e.headers is not None else None
                raise RateLimitError(
                    "Rate limited by Trello",
                    retry_after=crm_retry_after(retry, 10),
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    f"Authentication failed (HTTP {e.code})",
                    status_code=e.code,
                    response_body=resp_body,
                )
            raise self._handle_error(
                f"Trello API error {e.code}",
                status_code=e.code,
                response_body=resp_body,
            )
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request failed: {type(e).__name__}")
