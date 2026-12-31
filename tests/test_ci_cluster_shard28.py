"""ci-cluster shard28: separator-split secret single token.

sk:-<30> / ghp:-<30> / sk_:<30> rode catalog label while
sk-.<30> / sk/-<30> already refused; the split-secret gate
only joined whitespace tokens and required the exact prefix.
"""
from src.common.catalog_value import label_or_none


def test_separator_split_secret_single_token_refused():
    a = "A" * 30
    for bad in (f"sk:-{a}", f"ghp:-{a}", f"github_pat:-{a}",
                f"sk_:{a}", f"sk:-{a}"):
        assert label_or_none(bad) is None, bad
    for good in ("docs/guide: intro", "gpt-4.1",
                 "my_api_key_v2", "sk: intro",
                 "note: hello world"):
        assert label_or_none(good) == good, good
