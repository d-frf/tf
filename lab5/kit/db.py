# Lab 5: the database of one replica, for the txn-list-append workload.
#
# The state is a map from keys to lists. A transaction is a list of
# micro-operations ["r", k, None] and ["append", k, v] (see the Maelstrom
# workload txn-list-append).
#
#   db = DB()
#   db.execute(txn) -> (result, reads, writes), or None if the transaction aborts
#       runs txn on the current state WITHOUT changing it:
#         result  txn with the values of reads filled in (the reply to the client)
#         reads   the keys read by "r" operations
#         writes  [[k, new list], ...]: the value each written key must take
#   db.install(writes)
#       sets each written key to its new value
#
# Switch: NONDET=p makes execute abort with probability p, as a real database
# may abort a transaction for local reasons (a deadlock between concurrent
# transactions, a lock or statement timeout, lack of memory, ...). Each
# replica decides on its own.

import random
from os import environ

NONDET = float(environ.get('NONDET') or 0)

class DB:
    def __init__(self):
        self.data = {}

    def execute(self, txn):
        if random.random() < NONDET:
            return None
        new = {}                  # values written so far by this transaction
        result, reads = [], set()
        for f, k, v in txn:
            current = new.get(k, self.data.get(k))
            if f == 'r':
                reads.add(k)
                result.append([f, k, current])
            else:
                new[k] = (current or []) + [v]
                result.append([f, k, v])
        return result, sorted(reads), [[k, v] for k, v in new.items()]

    def install(self, writes):
        for k, v in writes:
            self.data[k] = v
