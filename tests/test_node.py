"""Raft's two RPCs, as pure decisions.

Every test here is a rule from the paper: terms only move forward, a node votes once per
term, a candidate's log must be at least as up to date, and entries are accepted only if the
preceding entry matches.
"""

from __future__ import annotations

from concord.log import Log
from concord.node import AppendEntries, Node, RequestVote, Role


def node(*, term: int = 1, voted_for: str | None = None, log_terms: tuple[int, ...] = ()) -> Node:
    log = Log()
    for entry_term in log_terms:
        log.append(entry_term, [f"c{log.last_index}"])
    return Node(id="n1", current_term=term, voted_for=voted_for, log=log)


def vote(**kwargs: object) -> RequestVote:
    defaults: dict[str, object] = {
        "term": 1,
        "candidate_id": "c1",
        "last_log_index": 0,
        "last_log_term": 0,
    }
    defaults.update(kwargs)
    return RequestVote(**defaults)  # type: ignore[arg-type]


def append(**kwargs: object) -> AppendEntries:
    defaults: dict[str, object] = {
        "term": 1,
        "leader_id": "l1",
        "prev_log_index": 0,
        "prev_log_term": 0,
        "entries": (),
        "leader_commit": 0,
    }
    defaults.update(kwargs)
    return AppendEntries(**defaults)  # type: ignore[arg-type]


def test_a_higher_term_request_vote_is_granted_and_updates_the_term() -> None:
    n = node(term=1)

    response = n.request_vote(vote(term=2, candidate_id="c1"))

    assert response.vote_granted
    assert response.term == 2
    assert n.current_term == 2
    assert n.voted_for == "c1"


def test_a_node_votes_at_most_once_per_term() -> None:
    n = node(term=1)
    n.request_vote(vote(term=2, candidate_id="c1"))

    response = n.request_vote(vote(term=2, candidate_id="c2"))

    assert not response.vote_granted
    assert n.voted_for == "c1"


def test_re_asking_for_the_same_vote_is_granted_again() -> None:
    n = node(term=1)
    n.request_vote(vote(term=2, candidate_id="c1"))

    response = n.request_vote(vote(term=2, candidate_id="c1"))

    assert response.vote_granted


def test_a_lower_term_request_vote_is_refused_without_changing_anything() -> None:
    n = node(term=5, voted_for="c9")

    response = n.request_vote(vote(term=4, candidate_id="c1"))

    assert not response.vote_granted
    assert response.term == 5
    assert n.current_term == 5
    assert n.voted_for == "c9"


def test_a_candidate_with_a_stale_log_is_refused() -> None:
    n = node(term=1, log_terms=(1, 2))

    assert not n.request_vote(vote(term=2, last_log_index=1, last_log_term=1)).vote_granted
    assert n.request_vote(vote(term=2, last_log_index=3, last_log_term=3)).vote_granted


def test_a_candidate_with_the_same_term_but_a_shorter_log_is_refused() -> None:
    n = node(term=1, log_terms=(1, 2))

    assert not n.request_vote(vote(term=2, last_log_index=1, last_log_term=2)).vote_granted
    assert n.request_vote(vote(term=2, last_log_index=2, last_log_term=2)).vote_granted


def test_append_entries_appends_and_advances_the_commit_index() -> None:
    n = node(term=1)

    response = n.append_entries(append(term=2, entries=((1, "a"), (2, "b")), leader_commit=2))

    assert response.success
    assert response.match_index == 2
    assert [entry.command for entry in n.log.entries] == ["a", "b"]
    assert n.commit_index == 2


def test_append_entries_with_a_lower_term_is_refused() -> None:
    n = node(term=3)

    response = n.append_entries(append(term=2, entries=((1, "a"),)))

    assert not response.success
    assert n.log.entries == []


def test_append_entries_is_refused_when_the_previous_entry_does_not_match() -> None:
    n = node(term=1, log_terms=(1,))
    before = list(n.log.entries)

    response = n.append_entries(
        append(term=2, prev_log_index=1, prev_log_term=9, entries=((2, "x"),))
    )

    assert not response.success
    assert n.log.entries == before


def test_a_conflicting_suffix_is_truncated_before_appending() -> None:
    n = node(term=1, log_terms=(1, 2, 3))

    response = n.append_entries(
        append(term=4, prev_log_index=1, prev_log_term=1, entries=((2, "new"),))
    )

    assert response.success
    assert [(entry.index, entry.term, entry.command) for entry in n.log.entries] == [
        (1, 1, "c0"),
        (2, 4, "new"),
    ]


def test_the_commit_index_never_passes_the_end_of_the_log() -> None:
    n = node(term=1)

    n.append_entries(append(term=2, entries=((1, "a"),), leader_commit=9))

    assert n.commit_index == 1


def test_a_higher_term_append_entries_makes_a_candidate_step_down() -> None:
    n = node(term=3)
    n.role = Role.CANDIDATE

    n.append_entries(append(term=4))

    assert n.role is Role.FOLLOWER
    assert n.current_term == 4
    assert n.voted_for is None
