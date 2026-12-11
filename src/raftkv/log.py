"""The replicated log.

A Raft log is append-only in the normal case and truncated only when a follower's entries
conflict with the leader's. The invariants that matter:

- indices are contiguous from 1,
- terms never decrease along the log,
- `term_at(0)` is 0, the term of "nothing" (the Raft paper's convention),

Everything here is pure and synchronous, which is what makes raft's safety properties
testable without a clock or a network.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LogEntry:
    term: int
    index: int
    command: str


@dataclass
class Log:
    entries: list[LogEntry] = field(default_factory=list[LogEntry])

    @property
    def last_index(self) -> int:
        return self.entries[-1].index if self.entries else 0

    @property
    def last_term(self) -> int:
        return self.entries[-1].term if self.entries else 0

    def term_at(self, index: int) -> int | None:
        """The term of the entry at `index`; 0 for index 0; None past the end."""
        if index == 0:
            return 0
        entry = self.entry_at(index)
        return entry.term if entry is not None else None

    def entry_at(self, index: int) -> LogEntry | None:
        if index < 1 or index > len(self.entries):
            return None
        return self.entries[index - 1]

    def append(self, term: int, commands: list[str]) -> None:
        """Append commands at `term`. Indices are assigned, never supplied.

        A leader appends entries from its own term, so taking the term once is both simpler
        and a stronger guarantee than letting callers pass indices.
        """
        if term < self.last_term:
            raise ValueError(f"terms must not decrease: {term} after {self.last_term}")
        base = self.last_index
        for offset, command in enumerate(commands, start=1):
            self.entries.append(LogEntry(term=term, index=base + offset, command=command))

    def truncate_from(self, index: int) -> None:
        """Drop the entry at `index` and everything after it."""
        if index < 1:
            raise ValueError("index must be at least 1")
        self.entries = self.entries[: index - 1]

    def entries_from(self, index: int) -> list[LogEntry]:
        return self.entries[index - 1 :]
