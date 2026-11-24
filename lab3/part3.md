# Part 3

## 1 With --latency 50 --rate 50, how many operations succeed? Using your traces, explain why the others fail. Is this a safety or a liveness problem?

### 1. How Many Operations Succeed?

Across the four runs recorded in `latency_log.txt`, between **180 and 200 operations succeed (`ok`)** per run (specifically: `182`, `200`, `195`, and `180`), while roughly **201 to 233 operations fail (`fail`)** and **30 to 32** end with indeterminate `:net-timeout` status (`info`).

---

### 2. Why Do the Others Fail? (Trace & Protocol Analysis)

With `--latency 50` (50ms one-way network latency, meaning 100ms round-trip time per phase and ~200ms for a full two-phase round) and `--rate 50` (one new client request arriving every 20ms), **multiple proposers overlap in flight on the same keys**.

Based on the execution traces and protocol mechanics, the failures stem from two issues:

1. **Dueling Proposers (Preemption in Phase 1 & Phase 2):**
* Coordinator $A$ runs Phase 1 (`prepare` with ballot $b_1$), collects promises (`prepare_grant`), and sends Phase 2 (`accept` with $b_1$).


* Because a round takes ~200ms and requests arrive every 20ms, Coordinator $B$ starts a new round on the same key 20ms later with a higher ballot $b_2 > b_1$ (`prepare_grant`), overwriting `promised` on the acceptors before $A$'s `accept` messages arrive.


* When $A$'s `accept(b_1, v)` reaches the acceptors, they reject it (`accept_refuse`) because $b_1 < \text{promised}$ ($b_2$). Coordinator $A$ fails to reach a `QW` write quorum and aborts with error `11` (`temporarily unavailable`).


* Similarly, if a proposer's Phase 1 `prepare` gets preempted before collecting `QR` grants, it fails with `prepare_refused` (error `11`).




2. **Linearizability Violation (`lin=NO` / `bad_keys=0,1,2`) due to Incomplete Quorum Collection & Uncommitted Read State:**
* Notice in `latency_log.txt` that **`lin=NO`** and **`cas_ok=0`** in several runs. In the `quorum()` helper (`if len(replies) == q: done(replies)`), the proposer only waits for the *first* `q` replies (which includes the fast local self-reply at `0ms`, plus the first remote reply at `100ms`).


* If the single remote reply in Phase 1 (`QR=2` out of 3 nodes) is a **refusal** (`granted=False`) while the local reply was a grant, `len(granted_replies)` is only `1 < QR` and `len(refused_replies)` is only `1 < N - QR + 1`—so `on_prepare_replies` neither commits nor aborts, leaving the operation hanging until Jepsen times it out (`info=30..32`, `:net-timeout`).


* Even more critically, in `read()`, returning the value after Phase 1 *without* running Phase 2 to write back (commit) the adopted value to a majority violates linearizability (`lin=NO`): if a writer only managed to get its `accept` onto 1 acceptor (plus itself = 2, or 1 remote acceptor before crashing/timing out) and a reader sees it on 1 acceptor during Phase 1 and returns it *without* completing Phase 2, a subsequent reader might contact the other two acceptors and miss that value (stale read).





---

### 3. Is This a Safety or a Liveness Problem?

* **The high rate of `fail=201..233` (error `11` aborts under contention) is a *Liveness* problem** (specifically, **livelock / dueling proposers** — the classic FLP/Paxos contention issue where proposers continually preempt each other's ballots before either can finish Phase 2, preventing progress even though no bad state is written).
* **However, `lin=NO` (`bad_keys=0,1,2`) in `latency_log.txt` indicates an additional *Safety* bug**: in CASPaxos, **reads must also run Phase 2** (writing back the adopted value to a `QW` quorum) before returning to the client so that any partially-accepted value discovered in Phase 1 is guaranteed to be durable across a majority before being exposed externally.