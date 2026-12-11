# Raft KV

Raft consensus with a key-value state machine, and a fault harness that breaks it on purpose.

> **Status: log and RPC decisions.** The replicated log and Raft's two RPCs — vote and
> append — exist as pure state transitions with 18 tests. Persistence, elections,
> replication, the state machine, the client and the fault harness are not built yet. See
> [the plan](docs/PLAN.md).

```bash
make setup
make check
```
