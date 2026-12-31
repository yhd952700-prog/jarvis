"""Perl POD document summary single exit, backed by tree-sitter-pod.

tree-sitter-pod 1.1 (Artistic-2.0, already declared; see
``src/documents/pod_job.py``) is the sole POD parsing authority;
this module only exposes that parse as a daily entry
(patrol-entry-wiring29): paste .pod, learn its =head/=item/=over/
=begin/=for and L<>/B<>/C<> counts plus =pod/=cut presence.
Only counts return -- heading, paragraph, link, code and body
text never echo. No =head or =pod, non-str or oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_pod"]

MAX_CHARS = 1_000_000


def summarize_pod(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted Perl POD, or None."""
    if type(value) is not str or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        raw = value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    import tree_sitter_pod
    from tree_sitter import Language, Parser

    try:
        tree = Parser(
            Language(tree_sitter_pod.language())).parse(raw)
    except Exception:
        return None
    counts = {"head1": 0, "head2": 0, "head3plus": 0, "item": 0,
              "over": 0, "begin": 0, "for": 0, "L": 0, "B": 0, "C": 0}
    has_pod = has_cut = False

    def node_text(node: Any) -> str:
        return raw[node.start_byte:node.end_byte].decode(
            "utf-8", "replace")

    stack: list[Any] = [tree.root_node]
    while stack:
        node = stack.pop()
        if node.type == "command_paragraph":
            cmd = content = ""
            for child in node.children:
                if child.type == "command":
                    cmd = node_text(child)
                elif child.type == "content":
                    content = node_text(child).strip()
            if cmd in ("=head1", "=head2") and content:
                counts[cmd[1:]] += 1
            elif cmd.startswith("=head") and cmd[5:].isdigit() \
                    and content:
                if int(cmd[5:]) >= 3:
                    counts["head3plus"] += 1
            elif cmd == "=item" and content:
                counts["item"] += 1
            elif cmd == "=over" and (not content
                                     or content.isdigit()):
                counts["over"] += 1
        elif node.type == "begin_paragraph":
            if any(c.type == "format_name" for c in node.children):
                counts["begin"] += 1
        elif node.type == "for_paragraph":
            if any(c.type == "format_name" for c in node.children):
                counts["for"] += 1
        elif node.type == "pod_paragraph":
            if node_text(node).strip() == "=pod":
                has_pod = True
        elif node.type == "cut_paragraph":
            if node_text(node).strip() == "=cut":
                has_cut = True
        elif node.type == "interior_sequence":
            letter = ""
            has_content = False
            for child in node.children:
                if child.type == "sequence_letter":
                    letter = node_text(child)
                elif child.type in ("content", "interior_sequence"):
                    has_content = True
            if letter in counts and has_content:
                counts[letter] += 1
        stack.extend(node.children)
    if not (counts["head1"] or counts["head2"]
            or counts["head3plus"] or has_pod):
        return None
    return {
        "head1_count": counts["head1"],
        "head2_count": counts["head2"],
        "head3plus_count": counts["head3plus"],
        "item_count": counts["item"],
        "over_count": counts["over"],
        "begin_count": counts["begin"],
        "for_count": counts["for"],
        "link_count": counts["L"],
        "bold_count": counts["B"],
        "code_count": counts["C"],
        "has_pod": has_pod,
        "has_cut": has_cut,
    }
