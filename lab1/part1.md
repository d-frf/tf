# Maelstrom lin-kv: Specification, Assumptions, and First Claim
## Specification
A. Single client
A single client issues operations sequentially, waiting for each response before issuing the next.
- Read: read(k) returns the most recently stored value for key k.
- Write: write(k, v) stores v at key k and returns a successful response.
- Compare-and-set (CAS): cas(k, old, new) atomically checks the current value. If it equals old, the operation replaces it with new and succeeds. Otherwise, the value remains
 unchanged and the operation reports a CAS failure.
The initial state and the exact response format follow the workload's defined semantics.

## Multiple clients
We require the operations to behave as if they occurred in one sequential order
    that respects real-time ordering. This is linearizability.
- Concurrent read and write: A read overlapping a write to the same key may
    return the value from before the write or the value written by it, provided
    the result is consistent with a legal sequential ordering of all operations.
- Read after an acknowledged write: If a write of v completes successfully
    before a read of the same key starts, the read must return v, unless another
    write to that key occurs between them in the sequential ordering.
- Concurrent writes: Overlapping writes may be ordered either way, but the
    resulting reads must be consistent with one legal sequential ordering.
- Concurrent CAS: Each CAS acts atomically. Its comparison and conditional update
    cannot be interleaved with another operation on the same key.
## Consistency guarantee
    The intended consistency guarantee is linearizability.
    Every operation must appear to take effect at a single point between its
    invocation and response. The resulting order must respect the real-time order
    of non-overlapping operations and the sequential specification of read, write,
    and CAS.

## Assumptions
- Number of servers: Three servers.
- Failure model: Servers may crash and stop responding. We do not assume
    Byzantine failures. Clients may retry requests after timeouts.
- Network model: Messages may be delayed, reordered, or lost. A timeout does
    not prove that an operation failed; the server may have executed it without the
    response reaching the client.
- Timing assumptions: Message delays are unbounded, and there is no assumption
    that a timeout reliably distinguishes a failed server from a slow one.
- Other assumptions: Servers follow the protocol correctly. The initial state
    is well-defined. The implementation must account for duplicate requests if
    clients retry operations.


**First claim**:
Under the assumptions above, if at most f = 0 servers fail, the service
guarantees linearizable reads, writes, and CAS operations, provided the
implementation correctly serializes operations and handles communication
failures.

**First claim (revised)**:
Under the assumptions above, if at most f = 0 servers fail, the service does
not guarantee linearizable read, write and CAS operations. The current
implementation fails on correct serialization of operations and communication
delay management, allowing absolete reads from not synchronized replicas.

**Evidence**:
Not covered: Tolerance of server crashes, progress during network partitions, performance, and behavior under failures beyond the stated assumptions.

**Evidence update**:
The execution, obtained from history.txt, proves the rule violation "Read after
an aknowledge write" from specification. The write operation of value 3 by _p3_ on node _n1_ was totally confirmed with success on instant 1.953, but got the obsolete value 1 on the
instant 1.963. As there was no time overlap, the return of a previous state
breaks up the linearizability, due to the no mitigation of the assynchronous
replication.

## Not convered
- **Server fault tolerance**: the system behavior if f > 0 nodes fail
- **Progess on partitions**: The system ability to respond to clients during
network partitioning (availability vs consistency)
- **Performance**: Latency evaluation, throughput or time impact from
synchronization mechanisms.
