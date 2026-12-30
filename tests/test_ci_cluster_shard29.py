"""ci-cluster shard29: secret-stem table drift.

xoxb:/ghu:/glpat: + 30 rode catalog label (channel-composite
exemption stem list missed them) and sk/ghp/xoxb + space + 30
rode too (session split-secret regex excluded whitespace as
the separator).  Same root: stem table drift between faces.
"""
from src.common.catalog_value import label_or_none


def test_secret_stem_separator_variants_refused():
    a = "A" * 30
    for stem in ("sk", "ghp", "gho", "ghu", "ghs", "ghr",
                 "github_pat", "github-pat", "akia", "aiza",
                 "xox", "xoxb", "xoxp", "xoxa", "xoxr", "xoxs",
                 "glpat", "gsk", "hf", "npm", "pypi", "eyJ"):
        for bad in (f"{stem}:{a}", f"{stem}:_{a}"):
            assert label_or_none(bad) is None, bad
    for stem in ("sk", "ghp", "ghu", "xoxb", "glpat", "gsk"):
        assert label_or_none(f"{stem} {a}") is None, stem
    for good in ("alice:1001", "llama3:8b", "telegram:alice:1001",
                 "sk: intro", "sk intro", "docs/guide: intro",
                 "gpt-4.1", "my_api_key_v2"):
        assert label_or_none(good) == good, good
