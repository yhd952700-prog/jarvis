"""ci-cluster shard31: compound secret stems + long separators.

sk-ant:/sk_live:/whsec:/xoxe:/ASIA: + 30 rode catalog label
(stem tables listed only bare stems, compound credential
prefixes missed every face) and akia/aiza/eyJ with spaced or
repeated separators (akia - <30>, eyJ....<30>) rode too
(split-secret separator capped at 3 unspaced chars).
"""
from src.common.catalog_value import label_or_none


def test_compound_stem_and_long_separator_refused():
    a = "A" * 30
    for stem in ("sk-ant", "sk-proj", "sk_live", "sk_test",
                 "rk_live", "whsec", "xoxe", "xapp", "ASIA",
                 "AIzaSy", "dop_v1", "shpat", "sq0atp", "ya29"):
        for bad in (f"{stem}:{a}", f"{stem}:_{a}", f"{stem} {a}"):
            assert label_or_none(bad) is None, bad
    for stem in ("akia", "aiza", "eyJ", "sk", "ghp"):
        for sep in (" - ", " : ", "....", "----", "____", "::::"):
            assert label_or_none(f"{stem}{sep}{a}") is None, (stem, sep)
    for good in ("alice:1001", "llama3:8b", "telegram:alice:1001",
                 "sk: intro", "sk intro", "docs/guide: intro",
                 "gpt-4.1", "my_api_key_v2", "status: OK123"):
        assert label_or_none(good) == good, good
