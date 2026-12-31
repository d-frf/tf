| Error                  | Meaning                    | Explanation                                                                                                                      |
| ---------------------- | -------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **G1a**                | Aborted read               | A transaction reads a value written by another transaction that later aborts.                                                    |
| **Incompatible-order** | Inconsistent read order    | Two reads of the same key return lists that are not prefixes of each other.                                                      |
| **Lost-update**        | Lost update                | One transaction's update overwrites another transaction's update, causing it to be lost.                                         |
| **G0**                 | Write cycle                | A cycle of write-write (ww) dependencies exists.                                                                                 |
| **G1c**                | Circular information flow  | A cycle of dependencies involving reads and writes exists.                                                                       |
| **G-single**           | Single-key cycle           | A dependency cycle exists involving operations on a single key.                                                                  |
| **G2**                 | Anti-dependency cycle      | A cycle involving read-write (rw) dependencies exists, meaning transactions read states that exclude other transactions' writes. |
| **G2-realtime**        | Real-time dependency cycle | A G2 cycle requires real-time ordering constraints to occur, indicating a stale read.                                            |

### **Types of dependencies**

| Dependency           | Meaning                                                                          |
| -------------------- | -------------------------------------------------------------------------------- |
| **ww (write-write)** | One transaction writes a value after another transaction writes the same key.    |
| **wr (write-read)**  | One transaction reads a value written by another transaction.                    |
| **rw (read-write)**  | One transaction reads a state that does not include another transaction's write. |

**Important:** A cycle in the dependency graph means that no serial execution order can explain the observed transaction results.