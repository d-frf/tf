#!/usr/bin/env python3

# Lab 5: active replication of a database (txn-list-append) on the Raft log.
#
# The node a client contacts puts the transaction in the log. Every node
# executes every committed transaction, in log order, on its own copy of the
# database. The node that the client contacted replies with the result of
# its own execution.
#
#   ./run.sh txn-list-append active.py
#   NONDET=0.1 ./run.sh txn-list-append active.py

import logging
from ms import reply, run, trace
import raftlog
from db import DB

logging.getLogger().setLevel(logging.DEBUG)

db = DB()

def apply(index, txn):
    outcome = db.execute(txn)
    if outcome is None:
        trace('abort', index=index)
        return dict(type='error', code=14, text='aborted')
    result, reads, writes = outcome
    db.install(writes)
    return dict(type='txn_ok', txn=result)

def handle(msg):
    body = msg.body
    if body.type == 'init':
        raftlog.start(body.node_id, body.node_ids, apply)
        reply(msg, type='init_ok')
    elif raftlog.handle(msg):
        pass
    elif body.type == 'txn':
        raftlog.submit(body.txn, lambda result:
            reply(msg, **(result or dict(type='error', code=11, text='no leader'))))
    else:
        logging.warning('unknown message type %s', body.type)

run(handle)
