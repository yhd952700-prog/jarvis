"""通用企业邮箱连接器：IMAP 收信 + SMTP 发信（企业应用真操作线）。

补的缺口：既有邮件面只有 Gmail 专用 OAuth（google_workspace）与
Brevo 营销适配器，企业邮箱（自建/腾讯/阿里/Outlook 等 IMAP 服务）
接不进来。本模块只用标准库 imaplib/smtplib，不引新依赖、不造
第二套连接中心/审批/审计：

* 凭据口径与 CalDAV 先例一致：密码只用于本次连接、不存储、
  不进日志/审计正文/返回值；连接中心仍是账号与授权的唯一权威，
  本模块不存账号、不发 token。
* 读：list_recent 只取信头（From/Subject/Date），不拉正文附件；
  fetch_text 取单封纯文本正文（截断上限），附件只报文件名不下载。
* 写：send 恒经 approval_gate.WriteApprovalGate（默认 checker 走
  审批中心 decision_approval），未批/无单/无通道一律 fail-closed
  拒绝，绝不先发后报。提交/付款类敏感内容不在本面特批。
* 诚实分档：连接/登录/协议失败按 auth_error / network_error /
  protocol_error 如实抛 MailError，不返回假邮件、不冒充已连接。
* 主机守卫：默认拒私网/环回目标（复用 net_guard），本地测试账号
  须显式 allow_private=True（API 面不开放此开关，防 SSRF）。
"""
from __future__ import annotations

import email
import email.policy
import imaplib
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Any, Callable, Dict, List, Optional

from .approval_gate import WriteApprovalGate, default_gate

MAX_LIST = 50
MAX_BODY_CHARS = 20000


class MailError(Exception):
    """邮箱操作失败，kind 为诚实分档。"""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class MailConfig:
    host: str
    username: str
    imap_port: int = 993
    smtp_host: str = ""
    smtp_port: int = 465
    use_ssl: bool = True
    timeout: float = 15.0

    def validate(self) -> None:
        if not self.host.strip() or not self.username.strip():
            raise MailError("config_error", "邮箱服务器与账号不能为空")
        for port in (self.imap_port, self.smtp_port):
            if not (1 <= int(port) <= 65535):
                raise MailError("config_error", "邮箱端口不合法")

    @property
    def effective_smtp_host(self) -> str:
        return self.smtp_host.strip() or self.host


def _guard_host(host: str, allow_private: bool) -> None:
    """邮箱主机守卫：复用 net_guard 地址分类（A/B/C 单口径），
    只放行 C 类公网地址；解析失败 fail-closed。"""
    if allow_private:
        return
    import socket

    from src.ai.net_guard import classify_address

    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except OSError as exc:
        raise MailError("network_error", f"邮箱服务器域名解析失败：{exc}") from exc
    if not infos:
        raise MailError("network_error", "邮箱服务器域名解析为空")
    import ipaddress

    for info in infos:
        cls, _seg = classify_address(ipaddress.ip_address(info[4][0]))
        if cls != "C":
            raise MailError("ssrf_blocked",
                            "邮箱服务器地址不是公网地址，已被安全守卫拒绝")


def _imap_connect(config: MailConfig, password: str, factory: Optional[Callable] = None):
    if factory is not None:
        conn = factory(config)
    elif config.use_ssl:
        conn = imaplib.IMAP4_SSL(config.host, config.imap_port,
                                 ssl_context=ssl.create_default_context(),
                                 timeout=config.timeout)
    else:
        conn = imaplib.IMAP4(config.host, config.imap_port, timeout=config.timeout)
    try:
        conn.login(config.username, password)
    except imaplib.IMAP4.error as exc:
        _close_quietly(conn)
        raise MailError("auth_error", "邮箱登录被拒绝（账号或密码不对）") from exc
    except OSError as exc:
        _close_quietly(conn)
        raise MailError("network_error", f"连不上邮箱服务器：{exc}") from exc
    return conn


def _close_quietly(conn: Any) -> None:
    try:
        conn.logout()
    except Exception:
        pass


def _header(msg: Any, name: str) -> str:
    value = msg.get(name, "") if msg is not None else ""
    return str(value or "").strip()


def test_connection(config: MailConfig, password: str, *,
                    allow_private: bool = False,
                    imap_factory: Optional[Callable] = None) -> Dict[str, Any]:
    """真登录一次并数收件箱封数；成功才算接通，不冒充。"""
    config.validate()
    _guard_host(config.host, allow_private)
    conn = _imap_connect(config, password, imap_factory)
    try:
        typ, data = conn.select("INBOX", readonly=True)
        if typ != "OK":
            raise MailError("protocol_error", "邮箱收件箱打不开")
        count = int(data[0]) if data and data[0] else 0
        return {"status": "connected", "mailbox": "INBOX", "messages": count,
                "host": config.host, "username": config.username}
    except MailError:
        raise
    except Exception as exc:
        raise MailError("protocol_error", f"邮箱协议异常：{exc}") from exc
    finally:
        _close_quietly(conn)


def list_recent(config: MailConfig, password: str, *, limit: int = 20,
                allow_private: bool = False,
                imap_factory: Optional[Callable] = None) -> List[Dict[str, Any]]:
    """最近邮件信头（新→旧），只取头不取正文。"""
    config.validate()
    _guard_host(config.host, allow_private)
    limit = max(1, min(int(limit or 20), MAX_LIST))
    conn = _imap_connect(config, password, imap_factory)
    try:
        typ, _ = conn.select("INBOX", readonly=True)
        if typ != "OK":
            raise MailError("protocol_error", "邮箱收件箱打不开")
        typ, data = conn.search(None, "ALL")
        if typ != "OK":
            raise MailError("protocol_error", "邮箱搜索失败")
        ids = (data[0] or b"").split()[-limit:][::-1]
        rows: List[Dict[str, Any]] = []
        for mid in ids:
            typ, fetched = conn.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if typ != "OK" or not fetched or not isinstance(fetched[0], tuple):
                continue
            msg = email.message_from_bytes(fetched[0][1], policy=email.policy.default)
            rows.append({
                "id": mid.decode("ascii", "ignore"),
                "from": _header(msg, "From"),
                "subject": _header(msg, "Subject"),
                "date": _header(msg, "Date"),
            })
        return rows
    except MailError:
        raise
    except Exception as exc:
        raise MailError("protocol_error", f"邮箱协议异常：{exc}") from exc
    finally:
        _close_quietly(conn)


def fetch_text(config: MailConfig, password: str, message_id: str, *,
               allow_private: bool = False,
               imap_factory: Optional[Callable] = None) -> Dict[str, Any]:
    """单封纯文本正文（截断）+ 附件文件名清单（不下载附件）。"""
    config.validate()
    _guard_host(config.host, allow_private)
    if not str(message_id).strip().isdigit():
        raise MailError("config_error", "邮件编号不合法")
    conn = _imap_connect(config, password, imap_factory)
    try:
        typ, _ = conn.select("INBOX", readonly=True)
        if typ != "OK":
            raise MailError("protocol_error", "邮箱收件箱打不开")
        typ, fetched = conn.fetch(message_id.encode(), "(BODY.PEEK[])")
        if typ != "OK" or not fetched or not isinstance(fetched[0], tuple):
            raise MailError("not_found", "这封邮件找不到")
        msg = email.message_from_bytes(fetched[0][1], policy=email.policy.default)
        body = ""
        attachments: List[str] = []
        if msg.is_multipart():
            for part in msg.walk():
                disp = str(part.get("Content-Disposition") or "")
                if "attachment" in disp:
                    name = part.get_filename()
                    if name:
                        attachments.append(str(name))
                elif part.get_content_type() == "text/plain" and not body:
                    body = part.get_content()
        elif msg.get_content_type() == "text/plain":
            body = msg.get_content()
        return {
            "id": str(message_id),
            "from": _header(msg, "From"),
            "subject": _header(msg, "Subject"),
            "date": _header(msg, "Date"),
            "body": str(body)[:MAX_BODY_CHARS],
            "attachments": attachments,
        }
    except MailError:
        raise
    except Exception as exc:
        raise MailError("protocol_error", f"邮箱协议异常：{exc}") from exc
    finally:
        _close_quietly(conn)


def send_mail(config: MailConfig, password: str, *, to: str, subject: str,
              body: str, approval_id: Optional[str] = None,
              gate: Optional[WriteApprovalGate] = None,
              allow_private: bool = False,
              smtp_factory: Optional[Callable] = None) -> Dict[str, Any]:
    """发信恒审批：先过审批门才连 SMTP，未批绝不发出。"""
    config.validate()
    _guard_host(config.effective_smtp_host, allow_private)
    addr = parseaddr(to or "")[1]
    if "@" not in addr:
        raise MailError("config_error", "收件人地址不合法")
    (gate or default_gate()).require("mail.send", approval_id,
                                     adapter_name="mail_imap")
    msg = EmailMessage()
    msg["From"] = config.username
    msg["To"] = addr
    msg["Subject"] = str(subject or "")[:300]
    msg.set_content(str(body or ""))
    try:
        if smtp_factory is not None:
            server = smtp_factory(config)
        elif config.use_ssl:
            server = smtplib.SMTP_SSL(config.effective_smtp_host, config.smtp_port,
                                      context=ssl.create_default_context(),
                                      timeout=config.timeout)
        else:
            server = smtplib.SMTP(config.effective_smtp_host, config.smtp_port,
                                  timeout=config.timeout)
        try:
            server.login(config.username, password)
            refused = server.send_message(msg)
        finally:
            try:
                server.quit()
            except Exception:
                pass
    except smtplib.SMTPAuthenticationError as exc:
        raise MailError("auth_error", "邮箱登录被拒绝（账号或密码不对）") from exc
    except OSError as exc:
        raise MailError("network_error", f"连不上发信服务器：{exc}") from exc
    except smtplib.SMTPException as exc:
        raise MailError("protocol_error", f"发信协议异常：{exc}") from exc
    if refused:
        raise MailError("protocol_error", f"收件人被服务器拒绝：{sorted(refused)}")
    return {"status": "sent", "to": addr, "subject": msg["Subject"]}


def status() -> Dict[str, Any]:
    """设置连接行状态：能力面 + 审批通道，不含任何账号凭据。"""
    gate = default_gate()
    return {
        "capability": "imap_smtp",
        "label": "通用邮箱（IMAP/SMTP）",
        "credential_storage": "none_password_per_connection",
        "send_requires_approval": True,
        "approval_channel": gate.has_channel,
    }
