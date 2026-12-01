# Part 4


## 1 
A run escolhida apresenta a situação de _ballot\_takeover_, onde o nodo aumenta o seu ballot para competir por controlo 

Proposer 1 (Node A)      Acceptors (Quorum: S1, S2, S3)      Proposer 2 (Node B - Takeover)
       |                                |                                   |
       |--- prepare(b1) --------------->|                                   |
       |<-- promise(b1, v0, null) ------|                                   |
       |                                |                                   |
       |                                |<--- prepare(b2) [b2 > b1] --------|
       |                                |---- promise(b2, v1, b1) --------->|
       |                                |     (Node B captures promise)     |
       |                                |                                   |
       |--- accept(b1, v_old) --------->| [REJECTED: ballot b1 < b2]        |
       |    (Fails quorum)              |                                   |
       |                                |<--- accept(b2, v_new) ------------|
       |                                |     (X WRONG POINT: ignored       |
       |                                |      adopted value from quorum)  |
       |                                |--- accepted(b2, v_new) ---------->|


A run falhou quando o Proposer 2 enviou um ballor maior (prepare(b2)), conseguindo um quorum de promessas que retornam num valor aceite anteriormente (v1) para um ballot b1.
No entanto, na fase 2, (accept(b,v)) o proposer 2 não adotou v1, em vez de propor o seu valor novo (v_new) não adotado.

Esta situação viola a safety garantida pelo descarte do estado anteriormente aceite por um quorum, levando a um histórico não linearizável, vísivel como uma divergência.



A regra que resolveria o problema apresentado seria a regra sobre O proponente partir do valor com a votação mais elevada num quórum de promessas (adotando-o), aplicar-lhe a sua operação e propõe o resultado.

Isto porque se o Proponente 2 seguir rigorosamente esta regra ao receber promessas que contenham (v1, b1), é matematicamente exigido que este incorpore ou construa sobre v1, em vez de o substituir. Isto garante que qualquer valor aceite por um quórum anterior perdure, mesmo perante a tomada de controlo da votação, mantendo a consistência em todas as réplicas.

## 2
### a - Ballots are only numbers, without the node ID
Without unique node IDs as tie-breakers, two proposers can generate the exact same ballot number $b=1$ simultaneously and overwrite each other's accepted values because acceptors typically accept accept(b, v) if $b \ge \text{promised\_ballot}$.

Proposer 1 (S1)          Acceptors (S1, S2, S3)          Proposer 2 (S2)
      |                             |                             |
      |--- prepare(1) ------------->| (S1, S2 promise b=1)        |
      |<-- promise(1, null) --------|                             |
      |                             |<--- prepare(1) -------------|
      |                             |---- promise(1, null) ------>| (S2, S3 promise b=1)
      |                             |                             |
      |--- accept(1, V1) ---------->|                             |
      |<-- accepted(1, V1) ---------| (S1, S2 accept V1 -> CHOSEN)|
      |                             |                             |
      |                             |<--- accept(1, V2) ----------|
      |                             |---- accepted(1, V2) ------->| (S2, S3 accept V2 -> OVERWRITES V1!)


Result: $V_1$ was accepted by a quorum $\{S_1, S_2\}$ (so it was chosen), but $S_2$ had also promised ballot $1$ to Proposer 2. When Proposer 2 sends accept(1, V2), $S_2$ and $S_3$ accept it because $1 \ge 1$, erasing $V_1$ from the majority.

### b - Phase 1 waits for 1 promise; Phase 2 waits for 2 acceptances
With $N=3$, a Phase 1 quorum of size $1$ and a Phase 2 quorum of size $2$ do not necessarily intersect ($1 + 2 = 3 \not> 3$). A new proposer can gather its single promise from the one server that did not participate in the previous Phase 2 quorum.

Proposer 1 (S1)          Acceptors (S1, S2, S3)          Proposer 2 (S3)
      |                             |                             |
      |--- prepare(1) ------------->| (S1 promises b=1)           |
      |<-- promise(1, null) --------|                             |
      |--- accept(1, V1) ---------->|                             |
      |<-- accepted(1, V1) ---------| (S1, S2 accept V1 -> CHOSEN)|
      |                             |                             |
      |                             |<--- prepare(2) -------------|
      |                             |---- promise(2, null) ------>| (ONLY S3 promises; S3 has null!)
      |                             |                             |
      |                             |<--- accept(2, V2) ----------|
      |                             |---- accepted(2, V2) ------->| (S2, S3 accept V2 -> V1 LOST!)

**Result**: $V_1$ is chosen on $\{S_1, S_2\}$. Proposer 2 runs Phase 1 and stops after receiving one promise from $S_3$. Because $S_3$ never saw $V_1$, Proposer 2 thinks no value has been chosen, proposes $V_2$ at ballot $2$, and gets it accepted by $\{S_2, S_3\}$, overwriting $V_1$.

### c - A server that restarts forgets its promises and accepted values
If volatile memory is used for acceptor state, a server that participates in choosing a value can crash, reboot with blank state (promised = 0, accepted = null), and subsequently grant a promise without reporting the previously chosen value.

Proposer 1 (S1)          Acceptors (S1, S2, S3)          Proposer 2 (S3)
      |                             |                             |
      |--- prepare(1) ------------->| (S1, S2 promise b=1)        |
      |<-- promise(1, null) --------|                             |
      |--- accept(1, V1) ---------->|                             |
      |<-- accepted(1, V1) ---------| (S1, S2 accept V1 -> CHOSEN)|
      |                             |                             |
      |                        [S2 CRASHES]                       |
      |                        [S2 REBOOTS: state = null]         |
      |                             |                             |
      |                             |<--- prepare(2) -------------|
      |                             |---- promise(2, null) ------>| (S2 & S3 both return null!)
      |                             |                             |
      |                             |<--- accept(2, V2) ----------|
      |                             |---- accepted(2, V2) ------->| (S2, S3 accept V2 -> V1 LOST!)

**Result**: $V_1$ is chosen on $\{S_1, S_2\}$. $S_2$ crashes and forgets its accepted value. When Proposer 2 queries $\{S_2, S_3\}$, neither node has a record of $V_1$, allowing Proposer 2 to overwrite $V_1$ with $V_2$.

**Why are such executions hard to obtain in a 20-second run?**

- **Narrow Vulnerability Windows**: All three bugs require exact message interleavings or timing alignments. For instance, in (a), two proposers must pick the exact same ballot number at the exact same microsecond before either completes Phase 2. In (b), the second proposer's prepare must hit the only minority node ($S_3$) before background gossip or subsequent reads propagate $V_1$.

- **Low Fault Frequency in Short Windows**: In (c), a server must accept a value, crash immediately after sending the acknowledgment (before $S_1$ also participates in a later round), reboot, and then the very next quorum must happen to exclude the surviving acceptor ($S_1$). Within a 20-second test, crash/restart timers and network delays rarely align to hit that exact sequence of events.

- **Self-Healing via Subsequent Rounds**: In CASPaxos, every client operation executes a full Paxos round. If any normal operation succeeds shortly after a partial write, it forces state convergence across the majority, closing the window of vulnerability before a fault or race can exploit it.

## 3

In single-decree Paxos, the objective is to reach consensus on a single, static value once. Once chosen, that value is immutable.

In CASPaxos (Replicated State Machines without logs), the objective is state machine replication where each operation is a conditional modification (such as a Compare-And-Swap or read-modify-write) on a key's state. Applying your operation to the adopted value remains safe for the following reasons:

**Preserving Preceding State**: When a proposer gathers a quorum of promises, the highest-ballot value returned represents the latest accepted state or consensus point. By taking that adopted state and applying the new operation to it (e.g., computing new_state = operation(adopted_value)), the proposer correctly serializes its operation after all previously accepted state transitions.

**Quorum Intersection Safety**: Because Phase 1 promise quorums and Phase 2 accept quorums always intersect, any previously chosen or accepted state is guaranteed to be discovered by a new proposer. By building upon that discovered state rather than discarding it, the protocol prevents conflicting updates and lost writes, maintaining linearizability.


The two paradigms provide distinct guarantees regarding the chosen value:

### Single-Decree Paxos (Unchanged Proposal):

- **Guarantee**: Immutability and Finality. Once a value is chosen, it is locked in forever. Every subsequent round will adopt that exact value and propose it unchanged, ensuring that the consensus decision never mutates or progresses further.

### CASPaxos

- **Guarantee**: Linearizable State Transitions (Serializability). 
 Once a state value is chosen by a quorum, it serves as the authoritative current state of the replicated variable. 
 Rather than guaranteeing a static, unchanging value, it guarantees that every state transition builds securely upon the linear history of preceding operations,
 allowing the system to function as a dynamic key-value store without maintaining an operation log.


 ## 4
 
 Under assumptions of an asynchronous network with unbounded message delays, packet loss, and reordering; $N = 3$ symmetric servers operating under a crash-recovery model (where promises and accepted values survive crashes via persistent storage) and following the CASPaxos protocol faithfully; quorum sizes set to strict majority ($QR = 2, QW = 2$, ensuring quorum intersection $QR + QW > N$); and clients executing operations (reads, writes, and compare-and-swap CAS rounds) on replicated key states.
 
 If at most $f = 1$ server fails by crashing (provided its persistent acceptor state survives) or is isolated by a network partition, the service guarantees linearizability (lin=yes) for all operations.
 
 - Assumptions & Model:
    - Network: Asynchronous with packet loss, reordering, and unbounded delays.
    - Nodes: $N=3$ symmetric servers running CASPaxos per key, with crash-recovery persistence for promises and accepted values.
    - Quorums: Strict majorities ($QR = 2, QW = 2$) guaranteeing phase-1 and phase-2 intersection.
 - Guarantees:
    - Linearizability (lin=yes) and safety for all read, write, and CAS operations, ensuring no chosen value is ever lost or overwritten by a conflicting quorum.
 - Evidence:
    - Verified using the Knossos/Jepsen linearizability checker across Part 2 and Part 3 test logs (including ballot races, takeover runs, node crashes, and network partitions), confirming that safety is preserved (lin=yes) with zero invalid key states under concurrent proposer contention.
 - Not Covered:
    - Liveness and availability when $f \ge 2$ nodes fail or when the network
      splits such that no majority quorum can be formed; livelock mitigation or
      exponential backoff under extreme concurrent ballot contention; and client-side request deduplication or automatic retry idempotency.