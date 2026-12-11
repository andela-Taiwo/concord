# 0001: Safety is proven by exploration and a linearizability checker

## Status

Accepted

## Context

Raft's safety rules fail only under specific interleavings of crashes, delays and elections,
the kind of sequence nobody writes as an example test. There is no small reference Raft to
compare outputs with, and comparing against another implementation would only show that two
programs agree.

## Decision

- Node logic stays a pure function of state and message, so a scheduler can choose every
  delivery, drop, duplicate, timer and crash.
- On three-node clusters with a bounded number of terms and commands, every reachable state of
  the real code is explored, and the paper's safety properties are checked in every state; the
  first violation is reported as a shortest, replayable trace.
- Larger clusters are covered by seeded fault simulation, stated separately.
- Client-visible correctness is judged by an independent linearizability checker that imports
  nothing from the cluster.
- Every safety rule has a planted bug that one of these must catch.

## Consequences

- Claims carry their bounds (scenario, states, seeds).
- Time, randomness and the network must stay injected; RULES.md already requires this.
- Scenarios stay small because state spaces grow fast; the count is reported with each claim.
