"""ReAct (Reasoning + Acting) pattern implementation.

Implements the Thought-Action-Observation loop where the agent alternates
between reasoning about what to do next and taking actions through tools,
then integrating observations back into its reasoning.

This is the classic ReAct pattern from the paper "ReAct: Synergizing
Reasoning and Acting in Language Models" (Yao et al., 2022).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import time
import uuid


class ReActStepType(str, Enum):
    """Types of steps in a ReAct loop."""

    THOUGHT = "thought"
    """A reasoning step about what to do."""

    ACTION = "action"
    """A tool/action invocation."""

    OBSERVATION = "observation"
    """The result of an action."""

    FINAL_ANSWER = "final_answer"
    """The final answer / goal reached."""


class StopReason(str, Enum):
    """Reasons a ReAct loop stops."""

    GOAL_REACHED = "goal_reached"
    """The agent produced a final answer."""

    MAX_STEPS = "max_steps"
    """Maximum number of steps reached."""

    ERROR = "error"
    """An unrecoverable error occurred."""

    NO_PROGRESS = "no_progress"
    """The agent is looping without making progress."""

    USER_INTERRUPT = "user_interrupt"
    """The user interrupted the process."""


@dataclass
class ReActStep:
    """A single step in the ReAct loop."""

    step_id: str
    step_type: ReActStepType
    content: str
    action_name: Optional[str] = None
    action_input: Optional[Dict[str, Any]] = None
    observation: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def __repr__(self) -> str:
        from src.common.trace_value import judged_enum_value
        return (f"ReActStep(step_id={self.step_id!r}, "
                f"step_type={judged_enum_value(self.step_type, [t.value for t in ReActStepType])!r})")

    def to_dict(self) -> Dict[str, Any]:
        from src.common.trace_value import (
            judged_action_input, judged_enum_value, judged_epoch_or_none,
            judged_metadata, judged_step_id_or_none, judged_text_or_none)
        return {
            "step_id": judged_step_id_or_none(self.step_id),
            "step_type": judged_enum_value(
                self.step_type, [t.value for t in ReActStepType]),
            "content": judged_text_or_none(self.content),
            "action_name": judged_text_or_none(self.action_name),
            "action_input": judged_action_input(self.action_input),
            "observation": judged_text_or_none(self.observation),
            "metadata": judged_metadata(self.metadata),
            "timestamp": judged_epoch_or_none(self.timestamp),
        }


@dataclass
class ReActResult:
    """Result of a ReAct reasoning + acting process."""

    steps: List[ReActStep]
    final_answer: Optional[str]
    stop_reason: StopReason
    total_steps: int
    actions_taken: int
    duration_ms: float
    success: bool

    def __repr__(self) -> str:
        return (f"ReActResult(stop_reason={self.stop_reason!r}, "
                f"success={self.success is True!r}, "
                f"total_steps={self.total_steps!r})")

    def to_dict(self) -> Dict[str, Any]:
        from src.common.trace_value import (
            judged_bool, judged_count, judged_duration_ms_or_none,
            judged_enum_value, judged_text_or_none)
        steps = [s.to_dict() for s in self.steps
                 if isinstance(s, ReActStep)] \
            if isinstance(self.steps, (list, tuple)) else []
        return {
            "steps": steps,
            "final_answer": judged_text_or_none(self.final_answer),
            "stop_reason": judged_enum_value(
                self.stop_reason, [t.value for t in StopReason]),
            "total_steps": judged_count(self.total_steps, len(steps)),
            "actions_taken": judged_count(self.actions_taken),
            "duration_ms": judged_duration_ms_or_none(self.duration_ms),
            "success": judged_bool(self.success),
        }

    @property
    def trace(self) -> str:
        """Generate a human-readable trace of the ReAct loop."""
        from src.common.trace_value import (
            judged_action_input, judged_enum_value, judged_text_or_none)
        lines = []
        steps = self.steps if isinstance(self.steps, (list, tuple)) else []
        for i, step in enumerate(
                [s for s in steps if isinstance(s, ReActStep)], 1):
            prefix = (judged_enum_value(
                step.step_type, [t.value for t in ReActStepType])
                or "unknown").upper()
            content = judged_text_or_none(step.content) or ""
            lines.append(f"[{i}] {prefix}: {content}")
            action_name = judged_text_or_none(step.action_name)
            if action_name:
                lines.append(f"    Action: {action_name}")
            action_input = judged_action_input(step.action_input)
            if action_input:
                lines.append(f"    Input: {action_input}")
            observation = judged_text_or_none(step.observation)
            if observation:
                lines.append(f"    Observation: {observation}")
        return "\n".join(lines)


class ReActAgent:
    """ReAct (Reasoning + Acting) agent.

    Implements the Thought -> Action -> Observation loop.
    The agent reasons about what to do, selects a tool/action,
    executes it, observes the result, and continues until it
    reaches the goal or hits a stop condition.

    The agent uses callback functions for reasoning (thought
    generation, tool selection) and action execution, making it
    compatible with any backend (LLM, rule-based, etc.).

    Usage::

        agent = ReActAgent(max_steps=10)

        def thinker(question, history, available_tools):
            # Decide what to do next
            return ReActDecision(
                thought="I need to calculate this",
                action="calculator",
                action_input={"expression": "2+2"},
            )

        def actor(tool_name, tool_input):
            # Execute the tool
            return ReactToolResult(output="4", success=True)

        result = agent.run(
            question="What is 2+2?",
            think_fn=thinker,
            act_fn=actor,
            available_tools=["calculator", "search"],
        )
    """

    def __init__(
        self,
        max_steps: int = 10,
        max_no_progress_steps: int = 3,
        action_timeout: float = 30.0,
    ):
        """Initialize the ReAct agent.

        Args:
            max_steps: Maximum total steps before stopping.
            max_no_progress_steps: Stop if no progress for this many steps.
            action_timeout: Timeout in seconds for each action.
        """
        from src.common.limit_value import clamped_limit

        # Loop caps: inf/NaN crashed range(), huge meant the
        # loop effectively never stops. Invalid -> shipped
        # default, finite -> clamped (cap-sweep 2026-12-26).
        self.max_steps = clamped_limit(
            max_steps, default=10, low=0, high=1000)
        self.max_no_progress_steps = clamped_limit(
            max_no_progress_steps, default=3, low=0, high=1000)
        self.action_timeout = action_timeout
        self._steps: List[ReActStep] = []

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(
        self,
        question: str,
        think_fn: Callable[..., "ReActDecision"],
        act_fn: Callable[..., "ReactToolResult"],
        available_tools: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> ReActResult:
        """Run the ReAct loop.

        Args:
            question: The question/task to solve.
            think_fn: Function that decides the next action.
                Signature: think_fn(question, history, available_tools, context)
                           -> ReActDecision
            act_fn: Function that executes an action.
                Signature: act_fn(tool_name, tool_input) -> ReactToolResult
            available_tools: List of available tool names.
            context: Additional context passed to think_fn.

        Returns:
            ReActResult with the full trace and final answer.
        """
        from src.common.reasoning_value import (
            judged_reasoning_mapping, judged_tools,
            reasoning_text_or_none, tool_name_or_none)
        if context is not None and type(context) is not dict:
            raise TypeError("context must be a dict")
        start_time = time.time()
        self._steps.clear()
        tools = judged_tools(available_tools)
        # reasoning-check-b: question/context never ride raw
        # to the thinker; a refused question fails closed
        # before any think/act call.
        judged_question = reasoning_text_or_none(
            question, required=True)
        if judged_question is None:
            self._add_step(
                ReActStepType.THOUGHT,
                "Error: question missing or refused")
            return ReActResult(
                steps=list(self._steps), final_answer=None,
                stop_reason=StopReason.ERROR,
                total_steps=len(self._steps), actions_taken=0,
                duration_ms=round(
                    (time.time() - start_time) * 1000, 2),
                success=False)
        question = judged_question
        ctx = judged_reasoning_mapping(context or {})

        action_count = 0
        no_progress_count = 0
        last_action_key = ""
        final_answer: Optional[str] = None
        stop_reason: Optional[StopReason] = None
        success = False

        for step_num in range(1, self.max_steps + 1):
            # --- Thought phase ---
            try:
                decision = think_fn(
                    question=question,
                    history=list(self._steps),
                    available_tools=tools,
                    context=ctx,
                )
            except Exception as e:
                stop_reason = StopReason.ERROR
                self._add_step(
                    ReActStepType.THOUGHT,
                    f"Error during thinking: {type(e).__name__}")
                break

            if type(decision) is not ReActDecision:
                stop_reason = StopReason.ERROR
                self._add_step(ReActStepType.THOUGHT,
                               "Error during thinking: invalid decision")
                break

            # Record the thought
            self._add_step(
                ReActStepType.THOUGHT,
                content=reasoning_text_or_none(decision.thought) or "",
                metadata={"step_num": step_num},
            )

            # Check if we have a final answer
            if decision.is_final is True:
                judged_answer = reasoning_text_or_none(
                    decision.final_answer, required=True)
                if judged_answer is None:
                    stop_reason = StopReason.ERROR
                    self._add_step(
                        ReActStepType.THOUGHT,
                        "Error: final answer missing or refused")
                    break
                final_answer = judged_answer
                self._add_step(
                    ReActStepType.FINAL_ANSWER,
                    content=judged_answer,
                )
                stop_reason = StopReason.GOAL_REACHED
                success = True
                break

            # --- Action phase ---
            action_name = tool_name_or_none(decision.action_name)
            if action_name is None or action_name not in tools:
                # No action, or a tool outside available_tools:
                # never execute, count as no progress.
                if decision.action_name:
                    self._add_step(
                        ReActStepType.OBSERVATION,
                        content="Error: tool not available",
                        metadata={"success": False},
                    )
                no_progress_count += 1
                if no_progress_count >= self.max_no_progress_steps:
                    stop_reason = StopReason.NO_PROGRESS
                    break
                continue
            if decision.action_input is not None and \
                    type(decision.action_input) is not dict:
                self._add_step(
                    ReActStepType.OBSERVATION,
                    content="Error: invalid action input",
                    metadata={"success": False},
                )
                no_progress_count += 1
                if no_progress_count >= self.max_no_progress_steps:
                    stop_reason = StopReason.NO_PROGRESS
                    break
                continue

            # reasoning-check-b: sensitive/shadow/labelled
            # action input never rides raw to the actor or
            # the step record.
            cleaned_input = judged_reasoning_mapping(
                decision.action_input or {})

            # Detect repeated actions (no progress)
            action_key = f"{action_name}:{_stable_hash(cleaned_input)}"
            if action_key == last_action_key:
                no_progress_count += 1
            else:
                no_progress_count = 0
            last_action_key = action_key

            if no_progress_count >= self.max_no_progress_steps:
                stop_reason = StopReason.NO_PROGRESS
                break

            # Record the action
            action_step = self._add_step(
                ReActStepType.ACTION,
                content=f"Executing {action_name}",
                action_name=action_name,
                action_input=cleaned_input,
            )
            action_count += 1

            # Execute the action
            try:
                result = act_fn(
                    tool_name=action_name,
                    tool_input=cleaned_input,
                )
            except Exception as e:
                result = ReactToolResult(
                    output="", success=False,
                    error=f"{type(e).__name__}")

            # --- Observation phase ---
            if type(result) is not ReactToolResult:
                result = ReactToolResult(
                    output="", success=False, error="invalid result")
            result_success = result.success is True
            judged_output = reasoning_text_or_none(result.output)
            judged_error = reasoning_text_or_none(result.error)
            if result_success and judged_output is None:
                result_success = False
                judged_error = "invalid output"
            observation_text = judged_output if result_success \
                else f"Error: {judged_error or 'tool failed'}"
            action_step.observation = observation_text

            self._add_step(
                ReActStepType.OBSERVATION,
                content=observation_text[:500],  # Truncate long observations
                metadata={
                    "action": action_name,
                    "success": result_success,
                },
            )

            if not result_success and result.fatal is True:
                stop_reason = StopReason.ERROR
                break

            # Check if we've reached the max steps
            if step_num >= self.max_steps:
                stop_reason = StopReason.MAX_STEPS
                break

        if stop_reason is None:
            stop_reason = StopReason.MAX_STEPS

        duration = (time.time() - start_time) * 1000

        return ReActResult(
            steps=list(self._steps),
            final_answer=final_answer,
            stop_reason=stop_reason,
            total_steps=len(self._steps),
            actions_taken=action_count,
            duration_ms=round(duration, 2),
            success=success,
        )

    # ------------------------------------------------------------------
    # Trace utilities
    # ------------------------------------------------------------------

    @property
    def steps(self) -> List[ReActStep]:
        """All steps from the last run."""
        from src.common.history_value import history_rows
        return [s for s in history_rows(self._steps)
                if type(s) is ReActStep]

    def thoughts(self) -> List[ReActStep]:
        """Get all thought steps."""
        return [s for s in self.steps
                if s.step_type is ReActStepType.THOUGHT]

    def actions(self) -> List[ReActStep]:
        """Get all action steps."""
        return [s for s in self.steps
                if s.step_type is ReActStepType.ACTION]

    def observations(self) -> List[ReActStep]:
        """Get all observation steps."""
        return [s for s in self.steps
                if s.step_type is ReActStepType.OBSERVATION]

    def action_history(self) -> List[Dict[str, Any]]:
        """Get a compact action history (action + observation pairs).

        Judged rows only (history-check-b): secret/shadow action,
        input or observation never re-present verbatim while the
        step ``to_dict`` face already judged them.
        """
        from src.common.history_value import (
            action_history_row, history_rows)
        history = []
        for step in history_rows(self._steps):
            row = action_history_row(step, ReActStepType.ACTION)
            if row is not None:
                history.append(row)
        return history

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _add_step(
        self,
        step_type: ReActStepType,
        content: str,
        action_name: Optional[str] = None,
        action_input: Optional[Dict[str, Any]] = None,
        observation: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ReActStep:
        """Create and append a ReAct step."""
        step = ReActStep(
            step_id=f"react_{uuid.uuid4().hex[:8]}",
            step_type=step_type,
            content=content,
            action_name=action_name,
            action_input=_judged_input_copy(action_input),
            observation=observation,
            metadata=metadata or {},
        )
        self._steps.append(step)
        return step


@dataclass
class ReActDecision:
    """The decision made by the thinker in a ReAct step.

    Attributes:
        thought: The reasoning behind the decision.
        action_name: Name of the tool/action to take (None if final).
        action_input: Parameters for the action.
        is_final: Whether this is the final answer.
        final_answer: The final answer text (if is_final is True).
    """

    thought: str
    action_name: Optional[str] = None
    action_input: Optional[Dict[str, Any]] = None
    is_final: bool = False
    final_answer: Optional[str] = None

    def __repr__(self) -> str:
        return (f"ReActDecision(action_name={self.action_name!r}, "
                f"is_final={self.is_final is True!r})")

    @classmethod
    def final(cls, thought: str, answer: str) -> "ReActDecision":
        """Create a final answer decision."""
        return cls(thought=thought, is_final=True, final_answer=answer)

    @classmethod
    def action(
        cls,
        thought: str,
        tool: str,
        tool_input: Optional[Dict[str, Any]] = None,
    ) -> "ReActDecision":
        """Create an action decision."""
        return cls(
            thought=thought,
            action_name=tool,
            action_input=tool_input or {},
        )


@dataclass
class ReactToolResult:
    """Result of executing a tool/action in the ReAct loop."""

    output: str
    success: bool = True
    error: Optional[str] = None
    fatal: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return (f"ReactToolResult(success={self.success is True!r}, "
                f"fatal={self.fatal is True!r})")

    @classmethod
    def ok(cls, output: str, **kwargs: Any) -> "ReactToolResult":
        """Create a successful result."""
        return cls(output=output, success=True, metadata=kwargs)

    @classmethod
    def fail(cls, error: str, fatal: bool = False) -> "ReactToolResult":
        """Create a failed result."""
        return cls(output="", success=False, error=error, fatal=fatal)


def _judged_input_copy(action_input: Any) -> Optional[Dict[str, Any]]:
    from src.common.trace_value import judged_action_input
    return judged_action_input(action_input)


def _stable_hash(obj: Any) -> str:
    """Bounded cycle-safe action identity (reasoning_value)."""
    from src.common.reasoning_value import action_key
    return action_key(obj)
