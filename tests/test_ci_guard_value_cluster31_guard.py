"""Guard: reserved-identity placeholder set has one authority
(ci-guard-value-cluster31).

Eight faces each copied the same six-member frozenset
(null/none/undefined/n/a/global_legacy/__unassigned__) beside
``principal_names.RESERVED_PRINCIPAL_IDENTITIES``, which already
declares itself the authority approval faces delegate to.  One
copy drifting (a placeholder added to the authority, missed in a
slice) lets that placeholder pose as a principal/issuer/record id
in exactly that slice.  They must alias the authority only.

Out of scope, different judgements: verdict/voice five-member
sets (no ``__unassigned__``), chain's squashed-spelling set
(globallegacy/unassigned/nan), member/notify/space two-member
space-id sets.
"""
import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

# module -> private alias name
FACES = {
    "auth_value": "_RESERVED_IDENTITIES",
    "identity_value": "_RESERVED_IDENTITIES",
    "model_value": "_RESERVED_IDENTITIES",
    "oauth_value": "_RESERVED_IDENTITIES",
    "provider_value": "_RESERVED_IDENTITIES",
    "record_value": "_RESERVED_IDS",
    "session_value": "_RESERVED_IDS",
    "token_value": "_RESERVED_IDENTITIES",
}

EXPECTED = frozenset({
    "null", "none", "undefined", "n/a", "global_legacy",
    "__unassigned__",
})


def test_faces_alias_authority_only():
    for module, alias in FACES.items():
        src = (COMMON / f"{module}.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        aliased = False
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module \
                    and node.module.endswith("principal_names"):
                for name in node.names:
                    if name.name == "RESERVED_PRINCIPAL_IDENTITIES" \
                            and name.asname == alias:
                        aliased = True
            if isinstance(node, ast.Assign):
                targets = [t.id for t in node.targets
                           if isinstance(t, ast.Name)]
                assert alias not in targets, (module, alias)
        assert aliased, (module, alias)


def test_authority_and_faces_behaviour():
    from src.common.principal_names import \
        RESERVED_PRINCIPAL_IDENTITIES

    assert RESERVED_PRINCIPAL_IDENTITIES == EXPECTED
    for module, alias in FACES.items():
        mod = importlib.import_module(f"src.common.{module}")
        assert getattr(mod, alias) is RESERVED_PRINCIPAL_IDENTITIES, \
            (module, alias)
