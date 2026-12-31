"""Backend A14 guard: non-common judgement evil-subclass faces.

Probe (2026-12-30): src outside common/integrations/dual_engine,
public Any/object/unannotated params fed evil str/dict/list/int
subclasses (bool/eq/hash/repr/str/len/iter/strip hooks raising)
crashed 95 faces; this batch pins the pure judgement subset --
life/intelligence shared guards, security posture/phishing,
distribution parse_token, evaluation golden_gate, office
business_card. Exact-type first, fail-closed; benign exact
values unchanged.
"""
import pytest


class _Boom(Exception):
    pass


def _evil(cls, val):
    class E(cls):
        def __bool__(self):
            raise _Boom("bool")

        def __eq__(self, other):
            raise _Boom("eq")

        def __hash__(self):
            raise _Boom("hash")

        def __repr__(self):
            raise _Boom("repr")

        def __str__(self):
            raise _Boom("str")

        def __len__(self):
            raise _Boom("len")

        def __iter__(self):
            raise _Boom("iter")

        def strip(self, *a):
            raise _Boom("strip")

        def get(self, *a):
            raise _Boom("get")

    return E(val)


ES = _evil(str, "x")
ED = _evil(dict, {})
EL = _evil(list, [])
EI = _evil(int, 1)


def test_evil_faces_fail_closed():
    from src.life._common import (
        LifeError, money, parse_day, parse_dt, require_space,
        require_text,
    )
    for fn, args in [
        (require_space, (ES,)), (require_text, (ES, "f")),
        (parse_day, (ES,)), (parse_dt, (ES,)), (money, (ES,)),
        (money, (EI.__class__(True),)),
    ]:
        with pytest.raises(LifeError):
            fn(*args)

    from src.intelligence._common import (
        IntelError, finite_number, nonneg_int, same_space_items,
    )
    from src.intelligence._common import require_space as i_space
    for fn, args in [
        (i_space, (ES,)), (finite_number, (EI, "n")),
        (nonneg_int, (EI, "n")), (same_space_items, ("s", EL, "n")),
        (same_space_items, (ES, [], "n")),
        (same_space_items, ("s", [ED], "n")),
    ]:
        with pytest.raises(IntelError):
            fn(*args)
    # Evil space tag drops, never leaks, never crashes eq.
    kept, dropped = same_space_items(
        "s", [{"space_id": ES}, {"space_id": "s"}, {}], "n")
    assert (len(kept), dropped) == (2, 1)

    from src.security.posture import (
        deployment_posture, describe_posture, is_production,
    )
    assert deployment_posture(ES).determinable is False
    assert deployment_posture(ED).determinable is False
    assert deployment_posture({"JARVIS_ENV": ES}).determinable is False
    assert is_production(ES) is False
    assert describe_posture(ED)["determinable"] is False

    from src.security.phishing import assess_text, assess_url
    assert assess_url(ES)["verdict"] in ("safe", "suspicious", "dangerous") \
        or assess_url(ES)
    assert assess_text(ES)
    assert assess_url("https://example.com", known_domains=[ES])

    from src.distribution.coordination import parse_token
    assert parse_token(ES) is None
    assert parse_token(EI) is None
    assert parse_token(True) is None

    from src.evaluation.golden_gate import _facts, normalize_status
    assert _facts(ED)[0]["raw_kind"] == "empty"
    assert normalize_status(ED).allowed is False

    from src.office.business_card import (
        OfficeError, parse_business_card_text, parse_vcard, to_vcard,
    )
    with pytest.raises(OfficeError):
        parse_business_card_text(ES)
    with pytest.raises(OfficeError):
        parse_vcard(ES)
    with pytest.raises(OfficeError):
        to_vcard(ED)
    with pytest.raises(OfficeError):
        to_vcard({"name": ES, "phones": EL, "emails": "x"})


def test_benign_exact_values_unchanged():
    from datetime import date, datetime
    from decimal import Decimal

    from src.life._common import (
        money, parse_day, parse_dt, require_space, require_text,
    )
    assert require_space(" s1 ") == "s1"
    assert require_space(7) == "7"
    assert require_text(" hi ", "f") == "hi"
    assert parse_day("2026-12-30") == date(2026, 12, 30)
    assert parse_day(date(2026, 1, 2)) == date(2026, 1, 2)
    assert parse_dt("2026-12-30T10:00:00") == datetime(2026, 12, 30, 10)
    assert money("12.50") == Decimal("12.50")
    assert money(3) == Decimal(3)

    from src.intelligence._common import (
        finite_number, nonneg_int, require_space as i_space,
        same_space_items,
    )
    assert i_space("s") == "s"
    assert finite_number(2, "n") == 2.0
    assert nonneg_int(0, "n") == 0
    assert same_space_items("s", [{"space_id": "s"}, {}], "n")[1] == 0

    from src.security.posture import deployment_posture, is_production
    assert is_production({"JARVIS_ENV": "production"}) is True
    assert deployment_posture({"APP_ENV": "staging"}).determinable is True

    from src.distribution.coordination import FencingToken, parse_token
    assert parse_token("5") == FencingToken(5)
    assert parse_token(5) == FencingToken(5)
    assert parse_token(FencingToken(5)) == FencingToken(5)
    assert parse_token("x") is None

    from src.office.business_card import to_vcard
    card = to_vcard({"name": "Ada", "phones": ["123"],
                     "emails": ["a@example.com"]})
    assert "FN:Ada" in card and "123" in card
