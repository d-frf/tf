#!/usr/bin/env python3

# Lab 2, Part 1 -- quorum key-value store ("wait for some").
#
# Design (Part 1):
#   - each server stores, for each key, only its value (no versions);
#   - write: the receiving server sends the new value to all servers (itself
#     included) and replies write_ok after Qw acknowledgements;
#   - read: the receiving server asks all servers for their value and replies
#     after Qr answers;
#   - cas: error 10 (not supported).
#
# Reader's rule (group decision, Part 1 question 1): return the value that
# appears most often among the Qr answers; on a tie, return the value of the
# server with the highest identifier (n2 > n1 > n0).
#
# Quorum sizes come from the environment: QR=1 QW=3 ./run.sh lin-kv q.py

import logging
from collections import Counter
from os import environ
from ms import reply, rpc, run, trace

# INFO, not DEBUG: ms.py logs every received message at DEBUG level from the
# reader thread, and those lines can get mixed with trace() lines written by
# the handler thread, which breaks ./timeline.py. messages.svg still has them.
logging.getLogger().setLevel(logging.INFO)

QR = int(environ.get('QR', '2'))
QW = int(environ.get('QW', '2'))

node_id = None
node_ids = []
store = {}          # key -> value (only the value)


def handle(msg):
    global node_id, node_ids
    t = msg.body.type

    # --- set-up ---------------------------------------------------------
    if t == 'init':
        node_id = msg.body.node_id
        node_ids = msg.body.node_ids
        logging.info('node %s initialized, QR=%d QW=%d', node_id, QR, QW)
        reply(msg, type='init_ok')

    # --- client requests ------------------------------------------------
    elif t == 'write':
        start_write(msg)
    elif t == 'read':
        start_read(msg)
    elif t == 'cas':
        reply(msg, type='error', code=10, text='cas not supported')

    # --- requests between servers ---------------------------------------
    elif t == 'put':
        store[msg.body.key] = msg.body.value
        reply(msg, type='put_ok')
    elif t == 'get':
        reply(msg, type='get_ok', value=store.get(msg.body.key))

    else:
        logging.warning('unknown message type %s', t)


# --- write: send to all, reply after QW acks ---------------------------

def start_write(req):
    key, value = req.body.key, req.body.value
    op = {'acks': 0, 'done': False}
    trace('write_start', key=key, value=value, client=req.src)

    def on_ack(_r=None):
        op['acks'] += 1
        if not op['done'] and op['acks'] >= QW:
            op['done'] = True
            trace('write_done', key=key, value=value, acks=op['acks'])
            reply(req, type='write_ok')

    for dest in node_ids:
        if dest == node_id:
            # "itself included": apply locally, it counts as one ack
            store[key] = value
            on_ack()
        else:
            rpc(node_id, dest, on_ack, type='put', key=key, value=value)


# --- read: ask all, reply after QR answers ------------------------------

def start_read(req):
    key = req.body.key
    op = {'answers': [], 'done': False}     # list of (server, value)

    def on_answer(server, value):
        op['answers'].append((server, value))
        if not op['done'] and len(op['answers']) >= QR:
            op['done'] = True
            value = choose(op['answers'])
            trace('read_done', key=key, answers=op['answers'], chosen=value)
            if value is None:
                reply(req, type='error', code=20, text='key does not exist')
            else:
                reply(req, type='read_ok', value=value)

    for dest in node_ids:
        if dest == node_id:
            on_answer(node_id, store.get(key))
        else:
            rpc(node_id, dest, lambda r, d=dest: on_answer(d, r.body.value),
                type='get', key=key)


def server_number(server):
    return int(server[1:])      # 'n2' -> 2


def choose(answers):
    """Most frequent value; tie -> value of the highest server id.

    'Key does not exist' (None) is treated like any other value.
    """
    counts = Counter(v for _, v in answers)
    best = max(counts.values())
    tied = [(s, v) for s, v in answers if counts[v] == best]
    return max(tied, key=lambda sv: server_number(sv[0]))[1]


run(handle)