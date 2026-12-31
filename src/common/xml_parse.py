"""XML 解析唯一权威（2026-12-19 全球扩展第十七批分片 A）。

src 内不可信 XML（XLSX 部件、pipelines XML 记录、arXiv Atom 响应）
一律经本单出口解析，委托 lxml（BSD-3-Clause，锁 6.1.3，pyproject
直接声明）硬化解析器，删四处标准库 ``xml.etree.ElementTree``
``fromstring``：旧面内部实体展开无上限（billion-laughs 探针实测
三层嵌套展开 3300 字符）、深嵌套无上限（5000 层照收）、外部 DTD
声明被静默忽略。

fail-closed 收紧（不回退旧解析器、不静默降级）：
- ``resolve_entities=False`` / ``no_network=True`` / ``load_dtd=False``
  / ``dtd_validation=False`` / ``attribute_defaults=False`` /
  ``huge_tree=False``（深度/文本节点走 libxml2 默认上限）/
  ``recover=False``；
- 任何 DOCTYPE 一律拒绝（内部/外部实体、外部 DTD 均不接受；
  XLSX 部件与 Atom 响应合法形态不带 DTD），实体节点同样拒绝；
- 空输入、非 bytes/str、畸形 XML 一律 :class:`XmlParseError`。

保旧契约：预定义实体（``&amp;`` 等）与 CDATA 正常解码、注释与
处理指令移除（与 ElementTree 默认一致）、命名空间标签/属性/
``find``/``findall``/``findtext``/``iter``/``text``/``tail`` 形状
不变。str 输入视为已解码文本（编码声明不二次解码）；bytes 输入
尊重 XML 声明与 BOM。
"""

from __future__ import annotations

from typing import Any, Union

__all__ = ["XmlParseError", "parse_xml", "local_name"]


class XmlParseError(ValueError):
    """XML 解析失败或被安全策略拒绝（fail-closed，不回退旧解析器）。"""


def _parser(etree: Any, *, encoding: str | None) -> Any:
    # 每次新建解析器：XMLParser 非线程安全共享对象，构造开销可忽略。
    return etree.XMLParser(
        encoding=encoding,
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        dtd_validation=False,
        attribute_defaults=False,
        huge_tree=False,
        recover=False,
        remove_comments=True,
        remove_pis=True,
        strip_cdata=True,
    )


def parse_xml(data: Union[bytes, str]) -> Any:
    """解析不可信 XML 并返回根元素；失败/被拒一律抛 XmlParseError。"""
    # 延迟导入 lxml（冷导入约 200ms）：只在真解析 XML 时付费，
    # 保 web_research 等模块的冷启动口径；缺失即 fail-closed 报错。
    try:
        from lxml import etree
    except ImportError as exc:
        raise XmlParseError("lxml 未安装，XML 解析不可用") from exc
    if isinstance(data, str):
        # Exact text copy: a str subclass encode()/strip() hook
        # parsed different XML than the declared text, or crashed
        # out of the XmlParseError contract (ci-other-cluster-a25).
        data = str.__str__(data)
        if not data.strip():
            raise XmlParseError("XML 输入为空")
        # 已解码文本：强制 UTF-8，声明里的 encoding 不得二次解码乱码。
        try:
            raw = data.encode("utf-8")
        except UnicodeEncodeError as exc:
            # Lone surrogates (JSON "\\ud800") are not UTF-8 text.
            raise XmlParseError("XML 输入含孤代理字符") from exc
        parser = _parser(etree, encoding="utf-8")
    elif isinstance(data, (bytes, bytearray)):
        if not bytes(data).strip():
            raise XmlParseError("XML 输入为空")
        raw = bytes(data)
        parser = _parser(etree, encoding=None)
    else:
        raise XmlParseError(f"XML 输入类型不支持：{type(data).__name__}")

    try:
        root = etree.fromstring(raw, parser=parser)
    except (etree.XMLSyntaxError, ValueError) as exc:
        raise XmlParseError(f"XML 解析失败：{exc}") from exc

    tree = root.getroottree()
    if tree.docinfo.doctype or tree.docinfo.internalDTD is not None:
        raise XmlParseError("XML 带 DOCTYPE/DTD，已按安全策略拒绝")
    for node in root.iter():
        if not isinstance(node.tag, str):
            # 实体节点（注释/PI 已在解析期移除）：不展开、不静默丢弃。
            raise XmlParseError("XML 含实体引用，已按安全策略拒绝")
    return root


def local_name(tag: Any) -> str:
    """Namespace-free local part of an element tag ("" for non-str tags).

    Sole authority for the ``{ns}name`` -> ``name`` strip that summary
    and document-job modules each copied as a private ``_local``.
    """
    return (str.__str__(tag).rsplit("}", 1)[-1]
            if isinstance(tag, str) else "")
