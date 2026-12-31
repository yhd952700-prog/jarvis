"""Relevance gate: decide whether retrieved chunks are relevant enough to answer.

Top-k retrieval always returns *something*, so "I searched and found 10 chunks"
is not evidence that the library contains an answer. This gate turns a ranked
list into an explicit verdict.

**Field contract (final; do not rename -- the gateway parses these keys):**

* ``status`` -- exactly ``"ok"`` or ``"no_relevant"``.
* ``reason`` -- ``null`` when ``status`` is ``"ok"``; otherwise one of
  ``"below_threshold"`` / ``"ambiguous"`` / ``"empty_corpus"``.
* ``top_score`` / ``runner_up_score`` -- highest and second-highest cosine
  score, ``null`` when there is no such candidate.
* ``thresholds`` -- the effective absolute floor and gap threshold for this
  call: ``{"min_top_score": float, "min_score_gap": float}``.
* ``hits`` -- the segment list. When ``status`` is ``"no_relevant"`` it MUST be
  an empty array; padding the list out to ``top_k`` is forbidden.

``empty_corpus`` (the library holds zero documents) and ``below_threshold`` /
``ambiguous`` (documents exist but none is relevant) are deliberately different
reasons: the caller has to tell the user "nothing has been ingested yet" versus
"nothing matches your question".

Decision rule (all comparisons use ``>=``: a value exactly on the threshold
passes, and this is covered by tests):

1. absolute floor: ``top_score >= min_top_score``;
2. relative gap between *documents*: the best chunk of each document counts
   once, and ``top_score - runner_up_document_score >= min_score_gap`` must
   hold, or ``top_score >= strong_match_similarity`` (a near-perfect match may
   have equally good neighbours);
3. lexical corroboration: the FTS5/BM25 path produced at least one candidate,
   and the top score clears the calibrated ``floor * (1 + min_top_gap)``
   margin.

``confident = absolute and (relative or strong_match or lexical)``. When nothing
is confident the reason is ``below_threshold`` if the absolute floor failed,
else ``ambiguous`` (the floor passed but the lead is not distinguishable).

Degenerate-vector exception (dev-only mock provider returns all-zero vectors,
so cosine scores carry no information at all): when every candidate scores
``0.0`` the absolute floor is meaningless, and the keyword path is the only
signal. In that case ``confident = lexical``; a zero-vector query with no
lexical match is still rejected as ``below_threshold``. This is why the mock
provider's keyword retrieval keeps working without lowering the real floor.

Zero-score opt-in: a caller that explicitly passes ``threshold <= 0.0`` (the
gateway test harness does this for the zero-vector mock provider) has already
declared zero scores acceptable, so all-zero candidates are not re-gated; the
store forwards ``zero_score_allowed=True`` for that call. Production callers
use a positive threshold, so this escape hatch does not weaken the real gate.

Why lexical corroboration is part of the gate (and why it is documented as a
compensator, not a quality claim): thresholds were tuned on the 34-document
hard evaluation set with the deterministic hashing embedder. Measured top-1
cosine similarity for the unanswerable query ("员工年假怎么申请") was **0.145**,
while genuinely answerable queries ranged **0.099-0.501** -- cosine alone
cannot separate the two populations. Keyword-heavy queries score low on that
embedder but are found by FTS5; requiring either a clear gap or lexical
corroboration restores them without letting the no-answer query through
(it produced zero lexical candidates).

What lexical corroboration is NOT (measured 2026-11-10, ollama
``nomic-embed-text``, 8 docs / 81 chunks): a "rare token" flag alone must not
overturn the gap band. The absolute ``document frequency <= 2`` definition of
a rare token is corpus-size-fragile -- on that corpus it fired for **19 of
20** probe queries (补贴/上限/支持/工程/2025 all have df <= 2 there), and the
three unanswerable queries it rescued were indistinguishable by score from
answerable ones (e.g. 氢燃料 question top ``0.6580`` vs 纯电动 question top
``0.6577``). Letting the flag decide turned the narrow band into "always
answer". The flag therefore stays computed and reported (``checks.lexical_rare``)
for the future evidence-check, but only the calibrated margin may rescue.

Measured sweep (2026-11-06, hashing embedder, 34 docs / 30 queries: 29
answerable + 1 unanswerable). ``strong_match_similarity`` was fixed at 0.85.
"FA" is the false-abstention count over the 29 answerable queries:

    min_top  min_gap  answerable_recall@5  no_answer_abstained  FA
    0.05     0.03     0.8621               1.0                  0
    0.08     0.05     0.8621               1.0                  0
    0.10     0.05     0.8276               1.0                  1
    0.15     0.05     0.7931               1.0                  4
    0.20     0.10     0.6552               1.0                  9

The chosen point is ``0.08 / 0.05``: it keeps the highest answerable recall
(0.8621) with zero false abstentions while rejecting the unanswerable query
(abstention 1.0). This is a **lexical retrieval baseline**.

Hard rule -- thresholds belong to the embedding model, not to this module:

* changing ``JARVIS_EMBEDDING_PROVIDER`` / ``JARVIS_EMBEDDING_MODEL`` (or the
  model behind an OpenAI-compatible endpoint) **requires** re-running
  ``python -m src.knowledge.evaluation --provider <provider>`` and adopting its
  ``recommended`` thresholds;
* a real model's cosine scores sit in a different range, so a lexical floor
  such as ``0.08`` becomes a near no-op (almost every candidate clears it);
  the gate then only abstains via the gap rule, and recall/abstention can
  silently degrade on other corpora;
* do not copy the numbers below onto a semantic model, and do not report the
  hashing baseline as a semantic quality claim.

Measured on 2026-11-06 with a real semantic model (Ollama ``nomic-embed-text``,
768-dim, same 34 docs / 30 queries): answerable recall@5 ``0.8793``, @10
``0.8966``, MRR ``0.7023``; no-answer abstained ``1.0``; false abstention
``0/29``. The sweep recommends **min_top 0.65 / min_gap 0.05 / strong 0.85**
(``holds_abstention=true``); the 0.65 absolute floor is the decisive rule, while
the gap keeps its lexical default because the measured data cannot distinguish
alternatives. Its margin is narrow and visible in
``recommended.observed_scores``: lowest answerable top score ``0.6759`` vs
highest unanswerable top score ``0.6280``. With the default ``0.08`` floor the
same run still abstained, but only because the gap rule fired -- the absolute
floor itself did not discriminate. The numeric env defaults below remain
hashing-tuned; a semantic provider never inherits them implicitly -- its own
calibration profile (or an explicit declaration) decides, see the next
paragraph.

**Which thresholds apply?** Not "whatever is in the env" -- the *actual*
embedder decides (``resolve_abstention_config``):

* ``hashing:sha256-bigram-512`` -> ``0.08 / 0.05 / 0.85`` (the measured
  lexical baseline);
* ``ollama:nomic-embed-text`` -> ``0.65 / 0.05 / 0.85`` (the measured real
  model profile);
* ``local:bge-small-zh-v1.5`` -> ``0.45 / 0.05 / 0.85`` (the measured
  in-process ONNX profile, V6; evidence in ``CALIBRATED_PROFILES``);
* ``mock`` (dev-only zero vectors) -> the hashing profile, but the degenerate
  branch below stays in charge;
* any other provider/model (for example an OpenAI-compatible embedding the
  user just configured) -> **uncalibrated**: a lenient gate
  (``-1.0 / 0.0 / 0.85``) that never abstains on a non-empty corpus. Copying
  another model's cosine thresholds here is forbidden: scores are a property
  of the embedding model, not of this module.

To enable strict abstention for a new provider: run
``python -m src.knowledge.evaluation --provider <provider>``, then set
``JARVIS_KB_ABSTAIN_CALIBRATED_FOR=<provider>:<model>`` **and all three**
threshold env vars from the run's ``recommended.env``. A declaration whose
identity does not match the live embedder, or that omits any threshold, stays
uncalibrated -- a half-set calibration is worse than none. The retrieval
metadata always states where the effective thresholds came from:
``retrieval.abstention_calibration`` = ``{"embedder", "calibrated",
"thresholds_from", "reason"}``, with ``thresholds_from="uncalibrated"`` when
there is no evidence for this embedder.

Environment overrides (all optional, checked per call so tests can pin them):

* ``JARVIS_KB_ABSTAIN_CALIBRATED_FOR`` (e.g. ``ollama:nomic-embed-text``)
* ``JARVIS_KB_ABSTAIN_MIN_SIMILARITY`` (default ``0.08``)
* ``JARVIS_KB_ABSTAIN_MIN_GAP`` (default ``0.05``)
* ``JARVIS_KB_ABSTAIN_STRONG_MATCH`` (default ``0.85``)

The three numeric defaults only apply to the hashing profile (and to a
declared calibration that completes all three); they are **not** reused for an
unknown provider.

Known limits (stated, not hidden): the relative gap is computed over
*documents* (each document counts once, at its best chunk score) because two
chunks of the same document can tie at chunk level and look like a weak lead;
a real semantic model with high absolute scores still bypasses the gap via
``strong_match_similarity``; and an unanswerable query whose *asked fact*
lives outside the corpus (same-domain near-miss, e.g. a salary question
against a revenue report) still passes when its scores clear the floor and
the document gap -- score intervals of answerable and unanswerable questions
overlap there, so only a downstream evidence-check can close that class. The
gate is deliberately conservative: a false abstention is reported separately
in the evaluation so it can never be hidden behind a good recall number.
Abstention judgement (calibrated profiles, declaration
completeness, env threshold parsing, floor/gap/strong/lexical/
degenerate decision, reasons and calibration metadata) sole
authority is the TypeScript core
``sidecar/src/knowledge-abstention.ts`` (dual-engine seventeenth
batch A, Paperclip validator judgement form); the Python
judgement is deleted and this module is the adapter only (env
shape extraction here; embedding/search/hit assembly stay Python
single truth). Sidecar unavailable fails closed: the search
raises, no verdict is fabricated.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

STATUS_OK = "ok"
NO_RELEVANT = "no_relevant"

REASON_BELOW_THRESHOLD = "below_threshold"
REASON_AMBIGUOUS = "ambiguous"
REASON_EMPTY_CORPUS = "empty_corpus"

ENV_MIN_SIMILARITY = "JARVIS_KB_ABSTAIN_MIN_SIMILARITY"
ENV_MIN_GAP = "JARVIS_KB_ABSTAIN_MIN_GAP"
ENV_STRONG_MATCH = "JARVIS_KB_ABSTAIN_STRONG_MATCH"
ENV_CALIBRATED_FOR = "JARVIS_KB_ABSTAIN_CALIBRATED_FOR"


def _env_shape() -> Dict[str, Optional[str]]:
    """Raw env values only; parsing/judgement is the TS core's."""
    return {
        "calibrated_for": os.environ.get(ENV_CALIBRATED_FOR),
        "min_similarity": os.environ.get(ENV_MIN_SIMILARITY),
        "min_gap": os.environ.get(ENV_MIN_GAP),
        "strong_match": os.environ.get(ENV_STRONG_MATCH),
    }


def _core_call(method, params, client=None, space_id=None):
    """Call the TS abstention core; transport failure propagates.

    Fail-closed: sidecar unavailable raises and the knowledge
    search fails loudly -- no verdict is fabricated and no Python
    fallback judgement runs.
    """
    from src.dual_engine.knowledge_abstention import (
        default_client,
        envelope_space_id,
    )

    core = client if client is not None else default_client()
    return core.call(method, envelope_space_id(space_id), params)


@dataclass(frozen=True)
class AbstentionConfig:
    """Threshold shape (values judged by the TS core; see module doc)."""

    min_top_similarity: float = 0.08
    min_top_gap: float = 0.05
    strong_match_similarity: float = 0.85

    @classmethod
    def from_env(cls, *, client=None, space_id=None) -> "AbstentionConfig":
        result = _core_call(
            "config_from_env", {"env": _env_shape()},
            client=client, space_id=space_id)
        return cls(**result["config"])

    def as_dict(self) -> Dict[str, float]:
        """The two thresholds exposed on ``retrieval.thresholds``."""
        return {
            "min_top_score": self.min_top_similarity,
            "min_score_gap": self.min_top_gap,
        }

    def _shape(self) -> Dict[str, float]:
        return {
            "min_top_similarity": float(self.min_top_similarity),
            "min_top_gap": float(self.min_top_gap),
            "strong_match_similarity": float(self.strong_match_similarity),
        }


def embedder_identity(provider, model, *, client=None, space_id=None) -> str:
    """Normalized ``provider:model`` key (judged by the TS core)."""
    result = _core_call(
        "identity", {"provider": provider, "model": model},
        client=client, space_id=space_id)
    return str(result["identity"])


def resolve_abstention_config(
    provider,
    model,
    *,
    pinned: Optional[AbstentionConfig] = None,
    client=None,
    space_id=None,
) -> Tuple[AbstentionConfig, Dict[str, Any]]:
    """Pick the gate for the live embedder (TS core sole authority)."""
    result = _core_call(
        "resolve_config",
        {
            "provider": provider,
            "model": model,
            "pinned": pinned._shape() if pinned is not None else None,
            "env": _env_shape(),
        },
        client=client, space_id=space_id)
    # The core judged the pin explicit; hand back the caller's own
    # object when the verdict config is exactly the pinned shape.
    if pinned is not None and result["config"] == pinned._shape():
        return pinned, dict(result["calibration"])
    return AbstentionConfig(**result["config"]), dict(result["calibration"])


def assess_confidence(
    similarities: Mapping[str, float],
    lexical_candidates: int,
    config: Optional[AbstentionConfig] = None,
    distribution_size: int = 5,
    empty_corpus: bool = False,
    zero_score_allowed: bool = False,
    lexical_rare_match: bool = False,
    *,
    client=None,
    space_id=None,
) -> Dict[str, Any]:
    """Score a candidate set (TS core sole authority; see module doc).

    Chunk ids and scores cross the IPC boundary, never content.
    """
    result = _core_call(
        "assess",
        {
            "similarities": [
                [str(chunk_id), float(score)]
                for chunk_id, score in similarities.items()
            ],
            "lexical_candidates": int(lexical_candidates),
            "config": config._shape() if config is not None else None,
            "env": _env_shape(),
            "distribution_size": int(distribution_size),
            "empty_corpus": bool(empty_corpus),
            "zero_score_allowed": bool(zero_score_allowed),
            "lexical_rare_match": bool(lexical_rare_match),
        },
        client=client, space_id=space_id)
    return dict(result)


def status_for(assessment: Mapping[str, Any], *, client=None,
               space_id=None) -> str:
    """Return ``"ok"`` or ``"no_relevant"`` for a verdict (TS core)."""
    result = _core_call(
        "status", {"assessment": dict(assessment)},
        client=client, space_id=space_id)
    return str(result["status"])
