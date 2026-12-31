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
import os

logging.getLogger().setLevel(logging.DEBUG)

db = DB()
committed_writes = {}   # log index -> list of keys written by that committed entry

# CERT_MODE = 'both'  # 'both' | 'reads' | 'writes'
CERT_MODE = os.environ.get('CERT_MODE','both')

def certify(index, entry):
    snapshot = entry.snapshot
    reads = set(entry.reads)
    writes = entry.writes
    write_keys = {k for k, _ in writes}

    conflicts = []
    for j in range(snapshot + 1, index):
        w_j = committed_writes.get(j)
        if not w_j:
            continue
        r_hit = sorted(reads & w_j) if CERT_MODE in ('both', 'reads') else []
        w_hit = sorted(write_keys & w_j) if CERT_MODE in ('both', 'writes') else []
        if r_hit or w_hit:
            conflicts.append({
                'index': j,
                'read_conflicts': r_hit,
                'write_conflicts': w_hit,
            })

    if conflicts:
        trace('certify', index=index, decision='abort', mode=CERT_MODE,
              snapshot=snapshot, reads=sorted(reads), writes=sorted(write_keys),
              conflicts=conflicts)
        return False

    db.install(writes)
    if write_keys:
        committed_writes[index] = write_keys
    trace('certify', index=index, decision='commit', mode=CERT_MODE,
          snapshot=snapshot, reads=sorted(reads), writes=sorted(write_keys),
          conflicts=[])
    return True
    
# def certify(index, entry):
#     # Called at every node, for every committed entry, in log order.
#     snapshot = entry.snapshot
#     reads = set(entry.reads)
#     writes = entry.writes
#     write_keys = {k for k, _ in writes}

#     # Check both read set and write set against all committed writes after snapshot.
#     conflicts = []
#     for j in range(snapshot + 1, index):
#         w_j = committed_writes.get(j)
#         if not w_j:
#             continue
#         r_hit = sorted(reads & w_j)
#         w_hit = sorted(write_keys & w_j)
#         if r_hit or w_hit:
#             conflicts.append({'index': j, 'read_conflicts': r_hit, 'write_conflicts': w_hit})

#     if conflicts:
#         trace('certify', index=index, decision='abort',
#               snapshot=snapshot, reads=sorted(reads), writes=sorted(write_keys),
#               conflicts=conflicts)
#         return False

#     db.install(writes)
#     if write_keys:
#         committed_writes[index] = write_keys
#     trace('certify', index=index, decision='commit',
#           snapshot=snapshot, reads=sorted(reads), writes=sorted(write_keys),
#           conflicts=[])
#     return True

def on_txn(msg):
    # Called at the node the client contacted (the delegate).
    snapshot = raftlog.applied()
    outcome = db.execute(msg.body.txn)
    if outcome is None:
        reply(msg, type='error', code=14, text='aborted')
        return
    result, reads, writes = outcome
    entry = dict(snapshot=snapshot, reads=reads, writes=writes)

    def done(decision):
        # Runs here when this node certifies the entry, with what certify
        # returned; decision is None if the entry never entered the log.
        if decision is None:
            reply(msg, type='error', code=11, text='no leader')
        elif decision:
            reply(msg, type='txn_ok', txn=result)
        else:
            reply(msg, type='error', code=30, text='txn-conflict')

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

# import logging
# from ms import reply, run, trace
# import raftlog
# from db import DB

# logging.getLogger().setLevel(logging.DEBUG)

# db = DB()

# def certify(index, entry):
#     # Called at every node, for every committed entry, in log order.
#     # TODO: decide whether the transaction commits; if so, install it.
#     # Return the decision: it is passed to done() at the delegate.
#     pass

# def on_txn(msg):
#     # Called at the node the client contacted (the delegate).
#     outcome = db.execute(msg.body.txn)
#     if outcome is None:
#         reply(msg, type='error', code=14, text='aborted')
#         return
#     result, reads, writes = outcome
#     # TODO: what goes in the log? Use raftlog.applied() if you need to know
#     # which state the transaction was executed on.
#     entry = None
#     def done(decision):
#         # Runs here when this node certifies the entry, with what certify
#         # returned; decision is None if the entry never entered the log.
#         if decision is None:
#             reply(msg, type='error', code=11, text='no leader')
#         # TODO: reply according to the decision
#     raftlog.submit(entry, done)

# def handle(msg):
#     body = msg.body
#     if body.type == 'init':
#         raftlog.start(body.node_id, body.node_ids, certify)
#         reply(msg, type='init_ok')
#     elif raftlog.handle(msg):
#         pass
#     elif body.type == 'txn':
#         on_txn(msg)
#     else:
#         logging.warning('unknown message type %s', body.type)

# run(handle)
