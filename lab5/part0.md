# Parte 0

```
What must hold for all the copies of a replicated state machine to stay equal? 
Which of these conditions does the Raft log give you, and which must the
database itself give you?
```


For all copies of a replicated state machine (RSM) to stay equal, two main conditions must hold:
1. Same initial state: All replicas start from the same state.
2. Same operations in the same order: All replicas execute exactly the same commands, in the same order.

- Raft guarantees agreement: All replicas agree on the order of committed log entries.
- The database guarantees deterministic execution: All replicas execute those entries identically and obtain the same resulting state.