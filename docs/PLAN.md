# Plan: raft-kv

## Core slice

A three-node cluster that elects a leader, replicates a log, survives node loss and serves a
key-value API — with a fault harness that injects the failures Raft exists to survive, and a
linearizability checker over recorded histories.

## Milestones

- [x] **0. Log.** Append with assigned indices, terms that never decrease, truncation for
      conflicts. 6 tests.
- [x] **1. RPC decisions.** RequestVote and AppendEntries as pure state transitions: one vote
      per term, up-to-date check (§5.4.1), previous-entry check, conflicting suffix truncation,
      commit never past the end of the log. 12 tests.
- [ ] **2. Persistence.** `current_term`, `voted_for` and the log survive a restart; a node
      that forgets its vote can vote twice in one term, which is how split brain starts.
- [ ] **3. Election.** Timers driven by the virtual clock; randomised timeouts from the
      scenario seed; a candidate becomes leader on a majority.
- [ ] **4. Replication.** Leader appends, followers ack, commit on majority, `commit_index`
      propagates on the next heartbeat.
- [ ] **5. Key-value state machine.** Apply committed entries; reads linearizable through the
      log; client with retries and at-most-once semantics via request ids.
- [ ] **6. Fault harness.** In-process network with latency, drops, partitions and crashes;
      deterministic from a seed. Split brain must never commit two different values.
- [ ] **7. Linearizability checker.** Record operation histories, check them against a
      sequential specification.
- [ ] **8. CLI and visualiser.** `put/get`, cluster status, and a read-only view of terms and
      logs.

## Invariants (see RULES.md)

Every one is pinned by a test, and the critical ones by a canary that breaks the code and
shows the test failing.

## Non-goals

- Snapshots and membership changes (stretch).
- Multiple clients, tenancy, or a real network.
- Performance claims: the harness is for correctness, not throughput.
