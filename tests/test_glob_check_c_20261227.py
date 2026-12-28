"""glob-check-c guards: shadow/invisible/consistency shapes."""
from src.common.path_glob import protected_path_match as match
from src.common.path_value import (
    glob_pattern_or_none,
    glob_relpath_or_none,
    literal_glob_pattern_or_none,
)

TOKEN = "a" * 24


def test_fullwidth_shadow_identity_matches():
    assert match("data/x.pem", ["ｄａｔａ/*.pem"]) is True
    assert match("ｄａｔａ/x.pem", ["data/*.pem"]) is True
    assert match("cert.pem", ["＊.pem"]) is True
    assert match("data/x.pem", ["data／*.pem"]) is True
    assert match("data／x.pem", ["data/*.pem"]) is True
    assert match("data\u00a0/x.pem", ["data/*.pem"]) is True
    assert match("data/x.pem", ["data\u00a0/*.pem"]) is True


def test_homoglyph_filler_noncharacter_refuse():
    # Garbage judgement reads protected, never unprotected.
    assert match("data/x.pem", ["dаta/*.pem"]) is True
    assert match("dаta/x.pem", ["data/*.pem"]) is True
    assert match("data\u2800/x.pem", ["data/*.pem"]) is True
    assert match("data/x.pem", ["data\u3164/*.pem"]) is True
    assert match("data\ufffc/x.pem", ["data/*.pem"]) is True
    assert match("data\ufdd0/x.pem", ["data/*.pem"]) is True
    assert match("data/x.pem", ["data\ufffe/*.pem"]) is True
    assert match("data\u17b4/x.pem", ["data/*.pem"]) is True
    assert glob_pattern_or_none("dаta/*.pem") is None
    assert glob_relpath_or_none("data\u2800/x.pem") is None


def test_split_secret_refuses():
    for shape in (f"sk-|{TOKEN}", f"s.k.-{TOKEN}", f"sk_-{TOKEN}",
                  f"sk- {TOKEN}"):
        assert glob_pattern_or_none(shape) is None
        assert glob_relpath_or_none(shape) is None
        assert literal_glob_pattern_or_none(shape + ".db", ".*.tmp") is None
    assert glob_pattern_or_none("docs/guide: intro") is not None


def test_literal_shadow_name_refuses():
    assert literal_glob_pattern_or_none("a\u2800.db", ".*.tmp") is None
    assert literal_glob_pattern_or_none("a\ufdd0.db", ".*.tmp") is None
    assert literal_glob_pattern_or_none("аdmin.db", ".*.tmp") is None


def test_globstar_covers_own_root():
    assert match("data", ["data/**"]) is True
    assert match("data/x", ["data/**"]) is True
    assert match("other", ["data/**"]) is False


def test_legitimate_names_keep():
    assert match("Москва/x.txt", ["Москва/*.txt"]) is True
    assert match("café/x.txt", ["café/*.txt"]) is True
    assert match("报告/x.txt", ["报告/*.txt"]) is True
    assert match("data/x.pem", ["data/*.pem"]) is True
    assert match("data/x.txt", ["data/*.pem"]) is False
    assert literal_glob_pattern_or_none("café.db", ".*.tmp") is not None
    assert literal_glob_pattern_or_none("Москва.db", ".*.tmp") is not None
