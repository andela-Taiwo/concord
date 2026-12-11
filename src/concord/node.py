"""One Raft node's decision logic.

The node is a state machine: it takes an RPC and a state and returns a response, with the
state change applied in place. No threads, no timers, no sockets — the clock and the network
belong to the simulator, which is the only way to test the safety rules without flakiness.

The rules implemented here are the paper's, and each one has a test:

- terms never move backwards, a lower-term message is refused;
- a node votes at most once per term, but re-answering the same candidate is idempotent;
- a vote is granted only when the candidate's log is at least as up to date (§5.4.1);
- AppendEntries checks the preceding entry's term before touching the log (§5.3);
- a conflicting suffix is truncated, then the leader's entries appended;
- commit_index never passes the end of the log.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from concord.log import Log


class Role(StrEnum):
    FOLLOWER = "follower"
    CANDIDATE = "candidate"
    LEADER = "leader"


@dataclass(frozen=True, slots=True)
class RequestVote:
    term: int
    candidate_id: str
    last_log_index: int
    last_log_term: int


@dataclass(frozen=True, slots=True)
class VoteResponse:
    term: int
    vote_granted: bool


@dataclass(frozen=True, slots=True)
class AppendEntries:
    term: int
    leader_id: str
    prev_log_index: int
    prev_log_term: int
    entries: tuple[tuple[int, str], ...] = ()
    leader_commit: int = 0


@dataclass(frozen=True, slots=True)
class AppendResponse:
    term: int
    success: bool
    match_index: int = 0


@dataclass
class Node:
    id: str
    current_term: int = 0
    voted_for: str | None = None
    log: Log = field(default_factory=Log)
    commit_index: int = 0
    role: Role = Role.FOLLOWER

    def request_vote(self, request: RequestVote) -> VoteResponse:
        if request.term < self.current_term:
            return VoteResponse(term=self.current_term, vote_granted=False)

        if request.term > self.current_term:
            self._start_term(request.term)

        if self.voted_for not in (None, request.candidate_id):
            return VoteResponse(term=self.current_term, vote_granted=False)

        if not self._candidate_is_up_to_date(request):
            return VoteResponse(term=self.current_term, vote_granted=False)

        self.voted_for = request.candidate_id
        return VoteResponse(term=self.current_term, vote_granted=True)

    def append_entries(self, request: AppendEntries) -> AppendResponse:
        if request.term < self.current_term:
            return AppendResponse(term=self.current_term, success=False)

        if request.term > self.current_term:
            self._start_term(request.term)
        self.role = Role.FOLLOWER

        if not self._matches_previous(request):
            return AppendResponse(term=self.current_term, success=False)

        for index, command in request.entries:
            if self.log.term_at(index) == request.term:
                continue  # already have this entry from this term
            if index <= self.log.last_index:
                self.log.truncate_from(index)
            self.log.append(request.term, [command])

        match_index = request.prev_log_index + len(request.entries)
        self.commit_index = min(max(request.leader_commit, self.commit_index), self.log.last_index)
        return AppendResponse(term=self.current_term, success=True, match_index=match_index)

    def _start_term(self, term: int) -> None:
        self.current_term = term
        self.voted_for = None
        self.role = Role.FOLLOWER

    def _candidate_is_up_to_date(self, request: RequestVote) -> bool:
        """§5.4.1: the candidate's last entry must be at least as recent as ours."""
        if request.last_log_term != self.log.last_term:
            return request.last_log_term > self.log.last_term
        return request.last_log_index >= self.log.last_index

    def _matches_previous(self, request: AppendEntries) -> bool:
        if request.prev_log_index > self.log.last_index:
            return False
        return self.log.term_at(request.prev_log_index) == request.prev_log_term
