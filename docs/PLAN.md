# Plan: Concord

## Core slice

A three-to-five-node cluster that elects a leader, replicates a log, survives node loss and
partitions, and serves a key-value API — with a fault harness that injects the failures Raft
exists to survive, and a linearizability checker over recorded histories.

## How correctness is proven

Raft bugs do not show up in happy-path tests. They show up when a leader crashes after
appending but before committing, when a partition heals and an old leader comes back, when a
message is delayed past a whole election. So every safety rule in [RULES.md](RULES.md) is
checked three independent ways:

- **Exhaustive exploration (the referee for small clusters).** Three nodes, up to three terms
  and three client commands: every reachable state is explored breadth first, where a step is
  one message delivered, dropped or duplicated, one timer firing, one crash or restart, or one
  client request. Every safety rule is checked in every state; a broken rule comes back as the
  shortest trace, which replays. The exploration drives the real node code, not a model.
- **Seeded fault simulation** for larger runs: five nodes, thousands of operations, random
  latency, drops, partitions and crashes, replayable from the seed.
- **An independent linearizability checker.** Client histories (invoke and return times,
  results) are checked against a sequential key-value specification by a checker that never
  imports the cluster code. A non-linearizable history is shrunk to a minimal one.
- **Planted bugs (canaries).** Deliberately broken versions that exploration, simulation or
  the checker must catch, each kept as a test.

Claims are stated with their bounds: "zero violations in all N reachable states of this
scenario", "zero non-linearizable histories in M seeded runs", never "correct".

## The numbers

- **Exploration:** zero violations of Election Safety, Log Matching, Leader Completeness and
  State Machine Safety in every reachable state of the standard scenarios, states counted.
- **Simulation:** zero safety violations and zero non-linearizable histories in 1,000 seeded
  five-node runs with partitions and crashes.
- **Liveness, stated separately:** with a majority connected and messages delivered within the
  election timeout, a leader is elected and every acknowledged write is applied within a
  stated number of timeouts.
- **Teeth:** at least 12 planted bugs, each caught with its shortest trace or minimal history:
  1. `voted_for` not persisted, so a restarted node votes twice in one term;
  2. the up-to-date check comparing only last index, not last term;
  3. a follower committing past the last entry the leader vouched for;
  4. new entries stamped with the leader's term instead of their own;
  5. a conflicting suffix appended over instead of truncated;
  6. a leader committing an entry from an earlier term by counting replicas (the Figure 8
     scenario);
  7. a stale leader serving reads without confirming it is still leader;
  8. `next_index` decremented below 1, or never decremented on rejection;
  9. a duplicated AppendEntries truncating entries the follower already acknowledged;
  10. a client retry applied twice (no request-id deduplication);
  11. a candidate counting its own vote twice, or votes from an older term;
  12. the state machine applying an entry before it is committed.

## Known defects found in review (fix first)

Both reproduced by running the code, and both are safety violations, not style:

- **A follower can commit entries the leader never vouched for.** `commit_index` is set to
  `min(leader_commit, last index of the whole log)`; Raft says `min(leader_commit, index of
  the last new entry)`. Reproduce: a follower holds `[1:x, 2:stale, 2:stale]`, a term-3
  leader sends a heartbeat with `prev_log_index=1`, `prev_log_term=1`, no entries and
  `leader_commit=3`. The follower reports `commit_index = 3` and would apply the two stale
  entries, which the new leader may overwrite. This breaks State Machine Safety (R9).
- **Entries carry no term of their own.** AppendEntries sends `(index, command)` and the
  follower stamps every entry with the request's term. A new leader replicating entries it
  received in an earlier term rewrites their terms, so two logs can agree on an
  (index, term) pair while holding different histories. That breaks Log Matching (R11), and
  with it the up-to-date check and the Figure 8 rule. Entries on the wire must be
  `(index, term, command)`, and the "already have it" check must compare the entry's own term.

Each fix lands test-first, with the reproduction kept as a test and later as a canary.

## Milestones

Each milestone has a success test, and none starts until the one before passes it.

- [x] **0. Log.** Append with assigned indices, terms that never decrease, truncation for
      conflicts.
- [x] **1. RPC decisions.** RequestVote and AppendEntries as pure state transitions: one vote
      per term, up-to-date check (§5.4.1), previous-entry check, conflicting suffix
      truncation. (Has the two defects above.)
- [ ] **2. The fixes and persistence.** Both defects fixed test-first. `current_term`,
      `voted_for` and the log written to disk before any reply, atomically; a crash at every
      write point leaves a state the node can restart from. *Success:* planted bugs 1, 3, 4
      and 5 caught.
- [ ] **3. Election.** Timers driven by the virtual clock; randomised timeouts from the
      scenario seed; a candidate becomes leader on a majority. *Success:* Election Safety
      holds in every reachable state of the three-node election scenarios; bugs 2 and 11
      caught.
- [ ] **4. Replication.** `next_index`/`match_index`, commit on majority only for entries of
      the current term, `commit_index` propagated on the next heartbeat. *Success:* Log
      Matching and Leader Completeness hold in every reachable state, including the Figure 8
      scenario; bugs 6, 8 and 9 caught.
- [ ] **5. Key-value state machine and client.** Apply committed entries in order; reads
      through the log or with a leadership check; retries with at-most-once semantics via
      request ids. *Success:* bugs 7, 10 and 12 caught.
- [ ] **6. Fault harness.** In-process network with latency, drops, duplicates, reordering,
      partitions and crashes; deterministic from a seed. *Success:* 1,000 seeded runs clean.
- [ ] **7. Linearizability checker.** Record histories, check them against the sequential
      specification, shrink failures. *Success:* every planted bug that reaches a client is
      caught by the checker alone.
- [ ] **8. CLI and visualiser.** `put/get/delete`, cluster status, `explore SCENARIO`
      printing the state count or the shortest trace, and a read-only view of terms and logs.

## Invariants (see RULES.md)

Every one is pinned by a test, checked in every explored state where it concerns
interleavings, and guarded by a canary that breaks the code and shows the test failing.

## Non-goals

- Snapshots and membership changes (stretch, after milestone 8).
- Multiple data centres, tenancy, or a real network.
- Performance claims beyond the stated exploration and simulation budgets.
