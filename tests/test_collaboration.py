"""Multi-Agent Collaboration tests（第二总线已删，见 test_orch_retire_six6）。"""
from src.ai.collaboration import MultiAgentTeam, Role


class _EchoProvider:
    def generate_with_retry(self, prompt, **kwargs):
        return f"OUT({prompt})"


class TestMultiAgentTeam:
    def test_hire_creates_role_specialized_agent(self):
        team = MultiAgentTeam(name="team", provider=_EchoProvider())
        rid = team.hire(Role.RESEARCHER)
        assert rid in team.members
        assert team.members[rid].role == Role.RESEARCHER
        assert team.members[rid].agent.agent_type == "researcher"
        assert team.member_ids(Role.RESEARCHER) == [rid]
