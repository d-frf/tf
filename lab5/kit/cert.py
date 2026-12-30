#!/usr/bin/env python3

# Lab 5: certification (deferred update) of txn-list-append on the Raft log.
#
# Your group's design goes here (Part 3). Start from active.py, which
# shows how to use raftlog and db. What changes:
#   - only the node the client contacts executes the transaction (on_txn);
#   - what goes in the log is not the transaction, but what the other nodes
#     need in order to decide, all in the same way, whether it commits;
#   - every node decides, in log order (certify).
#
#   ./run.sh txn-list-append cert.py
#
# Reply to the client with type='txn_ok', txn=<result>; or with
# type='error', code=30 (txn-conflict) if the transaction does not commit.
# Both are definite: the transaction did / did not take place.

import logging
from ms import reply, run, trace
import raftlog
from db import DB

logging.getLogger().setLevel(logging.DEBUG)

db = DB()

def certify(index, entry):
    # Called at every node, for every committed entry, in log order.
    # TODO: decide whether the transaction commits; if so, install it.
    # Return the decision: it is passed to done() at the delegate.
    pass

def on_txn(msg):
    # Called at the node the client contacted (the delegate).
    outcome = db.execute(msg.body.txn)
    if outcome is None:
        reply(msg, type='error', code=14, text='aborted')
        return
    result, reads, writes = outcome
    # TODO: what goes in the log? Use raftlog.applied() if you need to know
    # which state the transaction was executed on.
    entry = None
    def done(decision):
        # Runs here when this node certifies the entry, with what certify
        # returned; decision is None if the entry never entered the log.
        if decision is None:
            reply(msg, type='error', code=11, text='no leader')
        # TODO: reply according to the decision
    raftlog.submit(entry, done)

def handle(msg):
    body = msg.body
    if body.type == 'init':
        raftlog.start(body.node_id, body.node_ids, certify)
        reply(msg, type='init_ok')
    elif raftlog.handle(msg):
        pass
    elif body.type == 'txn':
        on_txn(msg)
    else:
        logging.warning('unknown message type %s', body.type)

run(handle)
