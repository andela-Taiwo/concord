# Concord

A key-value store replicated with Raft consensus, and a fault harness that breaks it on purpose.

> **Status: log and RPC decisions.** The replicated log and Raft's two RPCs — vote and
> append — exist as pure state transitions with 18 tests. Persistence, elections,
> replication, the state machine, the client and the fault harness are not built yet. See
> [the plan](docs/PLAN.md), which lists two safety defects found in review that come first.

```bash
make setup
make check
```
