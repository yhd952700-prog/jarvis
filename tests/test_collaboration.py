"""Multi-Agent Collaboration tests（未用派活面已删，见 test_orch_retire_five5）。"""
from src.ai.collaboration import (
    Role,
    MessageKind,
    AgentMessage,
    MessageBus,
    Collaborator,
    MultiAgentTeam,
)
from src.ai.employee import Agent


class _EchoProvider:
    """Returns a deterministic transform of the input prompt."""

    def __init__(self):
        self.prompts = []

    def generate_with_retry(self, prompt, **kwargs):
        self.prompts.append(prompt)
        return f"OUT({prompt})"


def _make_team(name="team"):
    return MultiAgentTeam(name=name, provider=_EchoProvider())


class TestMessageBus:
    def test_send_delivers_only_to_receiver(self):
        bus = MessageBus()
        msg = AgentMessage(
            id="m1", sender="a", receiver="b",
            kind=MessageKind.TELL, payload={},
        )
        bus.send(msg)
        assert bus.pending("b") == 1
        assert bus.pending("a") == 0
        assert bus.pending("c") == 0

    def test_broadcast_reaches_all_known_mailboxes(self):
        bus = MessageBus()
        bus.register("a")
        bus.register("b")
        bus.register("c")
        msg = AgentMessage(
            id="m1", sender="a", receiver="*",
            kind=MessageKind.TELL, payload={},
        )
        bus.send(msg)
        assert bus.pending("a") == 1
        assert bus.pending("b") == 1
        assert bus.pending("c") == 1

    def test_poll_drains_mailbox(self):
        bus = MessageBus()
        msg = AgentMessage(
            id="m1", sender="a", receiver="b",
            kind=MessageKind.TELL, payload={},
        )
        bus.send(msg)
        received = bus.poll("b")
        assert len(received) == 1
        assert received[0].id == "m1"
        assert bus.pending("b") == 0


class TestCollaborator:
    def test_send_receive_roundtrip(self):
        bus = MessageBus()
        a = Collaborator(
            agent=Agent(id="a", agent_type="general", name="a",
                        provider=_EchoProvider()),
            role=Role.GENERAL,
            bus=bus,
        )
        b = Collaborator(
            agent=Agent(id="b", agent_type="general", name="b",
                        provider=_EchoProvider()),
            role=Role.GENERAL,
            bus=bus,
        )
        a.send("b", MessageKind.ASK, {"q": "ready?"})
        received = b.receive()
        assert len(received) == 1
        assert received[0].sender == "a"
        assert received[0].kind == MessageKind.ASK
        assert received[0].payload == {"q": "ready?"}
        assert b.pending() == 0


class TestMultiAgentTeam:
    def test_hire_creates_role_specialized_agent(self):
        team = _make_team()
        rid = team.hire(Role.RESEARCHER)
        assert rid in team.members
        assert team.members[rid].role == Role.RESEARCHER
        assert team.members[rid].agent.agent_type == "researcher"
