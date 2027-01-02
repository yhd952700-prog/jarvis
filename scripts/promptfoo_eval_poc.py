"""Face 5 POC: run official promptfoo whole package on the suite.

Thin CI wrapper over the single exit
src.common.promptfoo_status.run_promptfoo_suite, so the clickable
promptfoo-check entry and this POC run the identical fixed
deterministic suite (eval/promptfoo/promptfooconfig.yaml, echo
provider, no model, telemetry hard-off) through the official CLI
(npx promptfoo@<pinned> eval). Exit 0 only if promptfoo itself
reports every test passed.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.promptfoo_status import run_promptfoo_suite  # noqa: E402


def main() -> int:
    result = run_promptfoo_suite()
    if "successes" in result:
        print(f"promptfoo successes={result['successes']} "
              f"failures={result['failures']} "
              f"errors={result['errors']}")
    if not result["passed"]:
        print("FAIL", result.get("reason",
                                 "deterministic suite did not "
                                 "fully pass"))
        if result.get("stderr_tail"):
            print(result["stderr_tail"])
        return 1
    print("PASS promptfoo official package deterministic eval")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
