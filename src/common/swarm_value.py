"""Swarm consensus judgement (ruflo audit 2026-12-29, MIT design).

Multi-agent votes settle only on a strict majority of distinct voters
meeting quorum; duplicates, ties and garbage never fabricate a decision.
"""
from __future__ import annotations


def judged_consensus(votes, quorum=1):
    """Return the winning choice str, or None when undecided.

    Each distinct voter counts once (first valid vote). Voter/choice
    must be exact non-empty str. quorum must be exact int >= 1 and the
    winner needs > half of distinct valid voters and >= quorum votes.
    """
    if type(votes) is not list:
        return None
    if type(quorum) is not int or quorum < 1:
        return None
    seen = {}
    for v in votes:
        if type(v) is not dict:
            continue
        voter, choice = v.get("voter"), v.get("choice")
        if type(voter) is not str or not voter.strip():
            continue
        if type(choice) is not str or not choice.strip():
            continue
        seen.setdefault(voter.strip(), choice.strip())
    if not seen:
        return None
    counts = {}
    for choice in seen.values():
        counts[choice] = counts.get(choice, 0) + 1
    winner, n = max(counts.items(), key=lambda kv: kv[1])
    if n < quorum or n * 2 <= len(seen):
        return None
    return winner
