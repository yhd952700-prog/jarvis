"""确定性推理引擎（十源 packages 层 reasoning 包的真实实现）。

把「推理」从工具注册表与 execution kernel（GoalDecomposer/PlanBuilder）
中抽成一个显式的推理原语维度：

- ``DeductiveReasoningStep``：前提 → 结论 + 置信度 + 依据。继承链式思维包的同名
  数据类，额外携带 ``conclusion``，因此同时兼容两套 API。
- ``Reasoner.deduce``：**确定性演绎**（forward-chaining 规则匹配），不依赖 LLM，
  结果可复现、可测试（NO-FAKE）。
- ``Reasoner.reason``：生成式推理，可选注入 provider；未注入真实 provider 时
  诚实降级（MOCK 回显），不伪造「智能」结论。

复用而非重写：``deduce`` 的结论可作为 ``execution.GoalDecomposer`` /
``PlanBuilder`` 的输入，不重复实现其已有能力。

历史说明：本模块即原 ``src/ai/reasoning.py``；多策略推理包
（chain_of_thought / reflection / react）并入 ``src/ai/reasoning/`` 后，
演绎引擎迁移于此，包级导出的 ``Reasoner`` 保持不变。

Judgement (forward-chaining closure: known set,
rule order per pass, already-known conclusion
skip, premise-subset firing, firing order,
confidence/justification picks; reason branch:
provider present with generate vs no-provider
fallback, confidence/justification picks) sole
authority is the TS core
``sidecar/src/reasoning-deductive-judgement.ts``
(IPC ``reasoning.deductive``, global_legacy
envelope -- this module does not touch
account/Space); the former Python judgement was
deleted (dual-engine 289A). This module is a
thin adapter probing only (container/element
shape, equality-id assignment, sorted premise
order, context list copy, provider presence,
hasattr generate, the generate call itself),
typed facts (equality ids, sorted id order,
probe outcomes, branch booleans) cross IPC,
premise/rule/conclusion/question/context/answer
text never crosses IPC and is refilled locally,
and a core outage fails closed. Narrowing
registered: deduce accepts only list/tuple
containers of exact str elements (the annotated
shape; arbitrary iterables/hashables with evil
eq/hash/lt probe order are refused, no
production caller passes them).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ..observability import observe
from .chain_of_thought import ReasoningStep as _ChainStep
from .chain_of_thought import StepType


def _judge(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import (
        reasoning_deductive_judgement as contract,
    )

    return contract.judge(
        method, contract.GLOBAL_SPACE, facts)


@dataclass
class DeductiveReasoningStep(_ChainStep):
    """一步推理：由一组前提推出一个结论。

    继承链式思维的 ``ReasoningStep``（``step_id`` / ``step_type`` /
    ``content`` 等），并补充演绎语义下的 ``conclusion`` 字段；``content``
    与 ``conclusion`` 保持一致。
    """

    conclusion: str = ""

    def to_dict(self) -> Dict[str, Any]:
        from src.common.reasoning_value import reasoning_text_or_none
        d = super().to_dict()
        d["conclusion"] = reasoning_text_or_none(self.conclusion)
        return d


def _make_step(
    premises: List[str],
    conclusion: str,
    confidence: float,
    justification: str,
) -> DeductiveReasoningStep:
    return DeductiveReasoningStep(
        step_id=f"rs_{uuid.uuid4().hex[:8]}",
        step_type=StepType.INFERENCE,
        content=conclusion,
        premises=list(premises),
        confidence=confidence,
        justification=justification,
        conclusion=conclusion,
    )


@dataclass
class Reasoner:
    """确定性演绎推理 + 可选生成式推理。

    ``deduce`` 的规则形如 ``(前提集合, 结论)``；当所有前提已知时推出结论。
    forward-chaining 会持续推导，直到没有新结论产生（闭包）。
    """

    @observe("Reasoner.deduce")
    def deduce(
        self,
        premises: List[str],
        rules: List[Tuple[List[str], str]],
    ) -> List[DeductiveReasoningStep]:
        """确定性演绎：返回所有可推出的结论（含推导顺序）。"""
        # Probe only: shape, equality ids and the
        # sorted premise order stay Python; the
        # closure verdict is the TS core's.
        from src.common.reasoning_value import (
            MAX_ITEMS, fact_key_or_none)
        local_rules: list[tuple[list[str], str]] = []
        try:
            if type(premises) not in (list, tuple):
                raise TypeError(
                    "premises must be a list or tuple of str")
            if len(premises) > MAX_ITEMS:
                raise ValueError("premises exceeds cap")
            ids: dict[str, int] = {}
            canonical: dict[int, str] = {}

            def assign(value: Any) -> int:
                # Shadow spellings are one fact; empty/filler/
                # secret facts never fire (reasoning-check).
                # A non-str fact is a shape error (TypeError,
                # the deduce contract), not a judged-text
                # refusal (ci43).
                if type(value) is not str:
                    raise TypeError(
                        "premises, conditions and conclusions "
                        "must be str")
                key = fact_key_or_none(value)
                if key is None:
                    raise ValueError(
                        "premises, conditions and conclusions "
                        "must be judged fact text")
                if key not in ids:
                    ids[key] = len(ids)
                    canonical[ids[key]] = key
                return ids[key]

            premise_ids = [assign(v) for v in premises]
            if type(rules) not in (list, tuple):
                raise TypeError(
                    "rules must be a list or tuple")
            if len(rules) > MAX_ITEMS:
                raise ValueError("rules exceeds cap")
            rule_facts: list[dict[str, Any]] = []
            for rule in rules:
                if type(rule) not in (list, tuple) \
                        or len(rule) != 2:
                    raise TypeError(
                        "each rule must be a "
                        "(conditions, conclusion) pair")
                conds, conclusion = rule
                if type(conds) not in (list, tuple):
                    raise TypeError(
                        "rule conditions must be a "
                        "list or tuple of str")
                if len(conds) > MAX_ITEMS:
                    raise ValueError("conditions exceeds cap")
                cond_ids = [assign(cond) for cond in conds]
                # Sorted premise order keeps duplicates: a rule
                # stated with a repeated condition reports it
                # repeated (ci43; set-dedup rewrote the rule).
                sorted_conds = sorted(
                    canonical[i] for i in cond_ids)
                conclusion_id = assign(conclusion)
                local_rules.append(
                    (sorted_conds, canonical[conclusion_id]))
                rule_facts.append({
                    "cond_ids": [ids[v]
                                 for v in sorted_conds],
                    "conclusion_id": conclusion_id,
                })
            facts: dict[str, Any] = {
                "probe_outcome": "value",
                "distinct_count": len(ids),
                "premise_ids": premise_ids,
                "rules": rule_facts,
            }
        except Exception as exc:
            verdict = _judge(
                "deduce", {"probe_outcome": "error"})
            if verdict.get("pick") == "raise_probe":
                raise exc
            raise
        verdict = _judge("deduce", facts)
        steps: list[DeductiveReasoningStep] = []
        for step in verdict["steps"]:
            sorted_conds, conclusion = \
                local_rules[step["rule"]]
            steps.append(_make_step(
                premises=sorted_conds,
                conclusion=conclusion,
                confidence=step["confidence"],
                justification=step["justification"],
            ))
        return steps

    @observe("Reasoner.reason")
    def reason(
        self,
        question: str,
        context: Optional[List[str]] = None,
        provider: Any = None,
    ) -> DeductiveReasoningStep:
        """生成式推理：用 provider 从上下文回答问题。

        未注入真实 provider 时诚实降级为确定性回显（confidence=0.0），
        绝不伪造「智能」结论。
        """
        # Probe only, in the old order: context
        # list copy, provider presence, hasattr
        # generate. The branch verdict (and its
        # confidence/justification) is the TS
        # core's; the generate call itself and
        # all text stay Python.
        from src.common.reasoning_value import (
            judged_context, reasoning_text_or_none)
        judged_question = reasoning_text_or_none(
            question, required=True)
        if judged_question is None:
            raise ValueError("question must be judged text")
        try:
            ctx = judged_context(context)
        except Exception as exc:
            verdict = _judge(
                "reason", {"ctx_outcome": "error"})
            if verdict.get("pick") == "raise_probe":
                raise exc
            raise
        provider_present = provider is not None
        has_generate = (
            hasattr(provider, "generate")
            if provider_present else None)
        verdict = _judge("reason", {
            "ctx_outcome": "value",
            "provider_present": provider_present,
            "has_generate": has_generate,
        })
        confidence = verdict["confidence"]
        justification = verdict["justification"]
        if verdict.get("pick") == "generate":
            raw = provider.generate(
                f"Question: {judged_question}\nContext: {ctx}",
            )
            conclusion = reasoning_text_or_none(raw, required=True)
            if conclusion is None:
                # Garbage provider output never rides as a
                # confident conclusion.
                conclusion = "<invalid-provider-output>"
                confidence = 0.0
                justification = "provider output refused"
        else:
            # 无真实 provider：诚实降级。
            conclusion = f"<no-provider> {judged_question}"
        return _make_step(
            premises=ctx,
            conclusion=conclusion,
            confidence=confidence,
            justification=justification,
        )
