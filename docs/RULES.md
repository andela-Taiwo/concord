# Invariants

| # | Invariant | Pinned by |
|---|---|---|
| R1 | Terms never move backwards; a lower-term message is refused | `test_a_lower_term_request_vote_is_refused_without_changing_anything`, `test_append_entries_with_a_lower_term_is_refused` |
| R2 | A node votes at most once per term | `test_a_node_votes_at_most_once_per_term` |
| R3 | Re-asking the same candidate is idempotent | `test_re_asking_for_the_same_vote_is_granted_again` |
| R4 | A vote requires the candidate's log to be at least as up to date | `test_a_candidate_with_a_stale_log_is_refused` |
| R5 | Entries are accepted only if the previous entry matches | `test_append_entries_is_refused_when_the_previous_entry_does_not_match` |
| R6 | A conflicting suffix is truncated before new entries are appended | `test_a_conflicting_suffix_is_truncated_before_appending` |
| R7 | `commit_index` never passes the end of the log, nor the last entry the leader vouched for (broken, see PLAN) | `test_the_commit_index_never_passes_the_end_of_the_log` |
| R8 | A higher term makes any role step down to follower | `test_a_higher_term_append_entries_makes_a_candidate_step_down` |
| R9 | State Machine Safety: no two nodes apply different commands at the same index | milestone 4 (exploration) |
| R10 | Election Safety: at most one leader per term | milestone 3 (exploration) |
| R11 | Log Matching: if two logs hold an entry with the same index and term, they are identical up to it (broken, see PLAN) | milestone 2 |
| R12 | Leader Completeness: an entry committed in a term is in the log of every leader of a later term | milestone 4 (exploration) |
| R13 | A leader commits by counting replicas only entries from its own term (Figure 8) | milestone 4 |
| R14 | `current_term`, `voted_for` and the log are durable before any reply | milestone 2 |
| R15 | Every client history is linearizable against the sequential key-value specification | milestone 7 |

## Rules of the codebase

- No wall clock and no sockets in `src/`: time and network belong to the simulator.
- Randomness (election timeouts) comes from a seeded stream.
- Every RPC is a pure function of state; the state change happens in one place.
