"""The replicated log: contiguous indices, terms that never go backwards, safe truncation."""

from __future__ import annotations

import pytest

from concord.log import Log


def log_with(*terms: int) -> Log:
    log = Log()
    for term in terms:
        log.append(term, [f"c{log.last_index}"])
    return log


def test_an_empty_log_has_index_zero_and_term_zero() -> None:
    log = Log()

    assert log.last_index == 0
    assert log.last_term == 0


def test_append_assigns_contiguous_indices() -> None:
    log = Log()

    log.append(1, ["a", "b"])

    assert [entry.index for entry in log.entries] == [1, 2]
    assert log.last_index == 2
    assert log.last_term == 1


def test_terms_never_decrease() -> None:
    log = log_with(1, 2)

    with pytest.raises(ValueError, match="term"):
        log.append(1, ["older"])


def test_term_at_returns_zero_before_the_first_entry() -> None:
    log = log_with(4, 5)

    assert log.term_at(0) == 0
    assert log.term_at(1) == 4
    assert log.term_at(2) == 5
    assert log.term_at(3) is None


def test_truncate_from_drops_that_entry_and_everything_after() -> None:
    log = log_with(1, 1, 2)

    log.truncate_from(2)

    assert log.last_index == 1
    assert log.last_term == 1


def test_reading_an_entry_out_of_range_returns_none() -> None:
    log = log_with(1)

    assert log.entry_at(1) is not None
    assert log.entry_at(2) is None
    assert log.entry_at(0) is None
