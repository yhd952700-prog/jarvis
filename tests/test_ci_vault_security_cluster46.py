"""vault/security cluster46: constructed + inline pattern census guard.

Static counting audit (2026-12-31): cluster44/45 censused only
``re.compile`` calls whose argument is a plain string literal
(302/72/3).  Two pattern classes sat outside that census entirely:
constructed compiles whose argument is built by concatenation,
f-string or ``join`` (redaction 35, leak_scan 3 -- 30 of them inside
``_LEAK_FEATURES`` splicing ``_BENIGN_VALUE``), and inline literal
patterns handed straight to ``re.sub/search/fullmatch/split/match``
(redaction 23, leak_scan 3, scan_value 3).  Statically evaluating the
constructed arguments shows exactly three duplicated texts (the shared
``_NAMED_ENTITY``/``_SPACED_LABEL``/``_SPACED_CN_LABEL`` mirrors) and
exactly one unevaluable site (the user-dependent compile inside
``_mask_system_user``); the inline class duplicates three texts across
redaction/leak_scan (QP soft-break, ``\\s``, ``[\\s.\\-_/]`` subs) and
one within redaction.  None of those copies was pinned: editing one
side would silently split redaction from the leak/export faces.  This
guard censuses both classes by AST (no imports, no probe
construction), registers the exact duplicate site-sets, and floors the
counts against shrink-to-green.
"""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("redaction", "leak_scan", "scan_value")
MIN_CONSTRUCTED = {"redaction": 35, "leak_scan": 3, "scan_value": 0}
MIN_INLINE = {"redaction": 23, "leak_scan": 3, "scan_value": 3}
REGISTERED_CONSTRUCTED_DUPLICATES = {
    frozenset({("redaction", "_NAMED_ENTITY"),
               ("leak_scan", "_NAMED_ENTITY")}): 1,
    frozenset({("redaction", "_SPACED_LABEL"),
               ("leak_scan", "_SPACED_LABEL")}): 1,
    frozenset({("redaction", "_SPACED_CN_LABEL"),
               ("leak_scan", "_SPACED_CN_LABEL")}): 1,
}
REGISTERED_INLINE_DUPLICATES = {
    frozenset({("redaction", "_decode_encoded_label", "sub"),
               ("leak_scan", "_evasion_view", "sub")}): 1,
    frozenset({("redaction", "_collapse_spaced_labels", "sub"),
               ("leak_scan", "_evasion_view", "sub")}): 2,
    # _grouped_id_shaped joined this duplicate text after first census
    # (search + sub sites); registered so editing one side splits red.
    frozenset({("redaction", "_valid_id_card", "sub"),
               ("redaction", "_bank_sub", "sub"),
               ("redaction", "pii_violations", "sub"),
               ("redaction", "_grouped_id_shaped", "search"),
               ("redaction", "_grouped_id_shaped", "sub")}): 1,
    # Entity-decode repl mirrors added after first census.
    frozenset({("leak_scan", "repl", "match"),
               ("redaction", "repl", "match")}): 1,
    frozenset({("leak_scan", "repl", "search"),
               ("redaction", "repl", "search")}): 1,
    frozenset({("leak_scan", "repl", "sub"),
               ("redaction", "repl", "sub")}): 1,
}
UNEVALUABLE = {("redaction", "func:_mask_system_user")}


def _tree(module):
    return ast.parse(
        (ROOT / "src" / "common" / f"{module}.py").read_text("utf-8"))


def _constants(tree):
    env = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name):
            try:
                env[node.targets[0].id] = ast.literal_eval(node.value)
            except Exception:
                pass
    return env


def _evaluate(node, env):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and isinstance(env.get(node.id), str):
        return env[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _evaluate(node.left, env), _evaluate(node.right, env)
        if left is not None and right is not None:
            return left + right
        return None
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                piece = _evaluate(value.value, env)
                if piece is None:
                    return None
                parts.append(piece)
            else:
                return None
        return "".join(parts)
    if isinstance(node, ast.Call) and isinstance(
            node.func, ast.Attribute) and node.func.attr == "join":
        sep = _evaluate(node.func.value, env)
        arg = node.args[0]
        if sep is None:
            return None
        if isinstance(arg, ast.Name) and isinstance(
                env.get(arg.id), (dict, tuple, list)):
            return sep.join(env[arg.id])
        if isinstance(arg, ast.GeneratorExp) and len(arg.generators) == 1:
            gen = arg.generators[0]
            if isinstance(gen.iter, ast.Name):
                source = env.get(gen.iter.id)
            else:
                try:
                    source = ast.literal_eval(gen.iter)
                except Exception:
                    source = None
            inner = arg.elt
            if source is not None and isinstance(inner, ast.Call) and \
                    isinstance(inner.func, ast.Attribute) and \
                    inner.func.attr == "join":
                inner_sep = _evaluate(inner.func.value, env)
                if inner_sep is not None:
                    return sep.join(inner_sep.join(item)
                                    for item in source)
        return None
    return None


def _constructed_sites(module):
    tree = _tree(module)
    env = _constants(tree)
    sites = []

    def walk(node, container):
        for child in ast.iter_child_nodes(node):
            walk(child, container)
        if isinstance(node, ast.Call) and isinstance(
                node.func, ast.Attribute) and node.func.attr == "compile" \
                and node.args and not isinstance(node.args[0], ast.Constant):
            sites.append((container, _evaluate(node.args[0], env)))

    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            if isinstance(node, ast.Assign) and isinstance(
                    node.targets[0], ast.Name):
                target = node.targets[0].id
            elif isinstance(node, ast.AnnAssign) and isinstance(
                    node.target, ast.Name):
                target = node.target.id
            else:
                target = "?"
            walk(node.value, target)
        elif isinstance(node, ast.FunctionDef):
            walk(node, "func:" + node.name)
    return sites


def _inline_sites(module):
    tree = _tree(module)
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node

    def enclosing(node):
        while node in parents:
            node = parents[node]
            if isinstance(node, ast.FunctionDef):
                return node.name
        return "<module>"

    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(
                node.func, ast.Attribute) and isinstance(
                node.func.value, ast.Name) and \
                node.func.value.id == "re" and \
                node.func.attr not in ("compile", "escape") and \
                node.args and isinstance(node.args[0], ast.Constant) and \
                isinstance(node.args[0].value, str):
            sites.append((enclosing(node), node.func.attr,
                          node.args[0].value))
    return sites


def _duplicates(groups):
    return {frozenset(sites): count
            for sites, count in groups.items() if count > 0}


def test_constructed_compile_census():
    by_text = collections.defaultdict(list)
    unevaluable = set()
    for module in MODULES:
        sites = _constructed_sites(module)
        assert len(sites) >= MIN_CONSTRUCTED[module], (module, sites)
        for container, text in sites:
            if text is None:
                unevaluable.add((module, container))
            else:
                by_text[text].append((module, container))
    assert unevaluable == UNEVALUABLE, unevaluable
    groups = collections.Counter()
    for sites in by_text.values():
        if len(sites) > 1:
            groups[frozenset(sites)] += 1
    assert _duplicates(groups) == REGISTERED_CONSTRUCTED_DUPLICATES


def test_inline_pattern_census():
    by_text = collections.defaultdict(list)
    for module in MODULES:
        sites = _inline_sites(module)
        assert len(sites) >= MIN_INLINE[module], (module, sites)
        for func, verb, text in sites:
            by_text[text].append((module, func, verb))
    groups = collections.Counter()
    for sites in by_text.values():
        if len(sites) > 1:
            groups[frozenset(sites)] += 1
    assert _duplicates(groups) == REGISTERED_INLINE_DUPLICATES


def test_version_pin():
    tree = _tree("redaction")
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name) and \
                node.targets[0].id == "REDACTION_VERSION":
            assert ast.literal_eval(node.value) == "58"
            return
    raise AssertionError("REDACTION_VERSION not found")
