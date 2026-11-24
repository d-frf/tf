#!/usr/bin/env python3

# Lab 2, Part 2 -- quorum key-value store ("agree on the newest").
#
# Design (Part 2, group decision, see ../part2.md):
#   - each server stores, for each key, its value and a version number;
#     a key that was never written has version 0;
#   - the version is produced by the server that receives the client's write:
#     it takes the version it has locally for the key and adds 1;
#   - write: the receiving server sends (value, version) to all servers
#     (itself included) and replies write_ok after Qw acknowledgements;
#   - a server that receives (value, version) stores it only if that version
#     is higher than the one it has; it acknowledges in both cases;
#   - read: the receiving server asks all servers for (value, version) and,
#     after Qr answers, returns the value with the highest version;
#   - cas: error 10 (not supported).
#
# Not decided by the group (left as in Part 1, no extra mechanism):
#   - two answers with the same version and different values: the reader
#     returns the first of them that arrived.
#
# Quorum sizes come from the environment: QR=2 QW=2 ./run.sh lin-kv q2.py

import logging
from os import environ
from ms import reply, rpc, run, trace

logging.getLogger().setLevel(logging.INFO)

QR = int(environ.get('QR', '2'))
QW = int(environ.get('QW', '2'))

node_id = None
node_ids = []
store = {}          # key -> (value, version)


def get_entry(key):
    return store.get(key, (None, 0))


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
        apply_put(msg.body.key, msg.body.value, msg.body.version)
        reply(msg, type='put_ok')
    elif t == 'get':
        value, version = get_entry(msg.body.key)
        reply(msg, type='get_ok', value=value, version=version)

    else:
        logging.warning('unknown message type %s', t)


def apply_put(key, value, version):
    """Store (value, version) only if version is higher than the local one."""
    _, current = get_entry(key)
    applied = version > current
    # where the information is compared (server side)
    trace('put_compare', key=key, value=value, incoming=version,
          current=current, applied=applied)
    if applied:
        store[key] = (value, version)


# --- write: create version, send to all, reply after QW acks -----------

def start_write(req):
    key, value = req.body.key, req.body.value
    version = get_entry(key)[1] + 1
    # where the information is created
    trace('version_created', key=key, value=value, version=version, client=req.src)

    op = {'acks': 0, 'done': False}

    def on_ack(_r=None):
        op['acks'] += 1
        if not op['done'] and op['acks'] >= QW:
            op['done'] = True
            trace('write_done', key=key, value=value, version=version, acks=op['acks'])
            reply(req, type='write_ok')

    for dest in node_ids:
        if dest == node_id:
            # "itself included": apply locally, it counts as one ack
            apply_put(key, value, version)
            on_ack()
        else:
            rpc(node_id, dest, on_ack,
                type='put', key=key, value=value, version=version)


# --- read: ask all, reply after QR answers with the highest version -----

def start_read(req):
    key = req.body.key
    op = {'answers': [], 'done': False}     # list of (server, value, version)

    def on_answer(server, value, version):
        op['answers'].append((server, value, version))
        if not op['done'] and len(op['answers']) >= QR:
            op['done'] = True
            server, value, version = choose(op['answers'])
            # where the information is compared (reader side)
            trace('read_done', key=key, answers=op['answers'],
                  chosen=value, version=version, from_server=server)
            if value is None:
                reply(req, type='error', code=20, text='key does not exist')
            else:
                reply(req, type='read_ok', value=value)

    for dest in node_ids:
        if dest == node_id:
            value, version = get_entry(key)
            on_answer(node_id, value, version)
        else:
            rpc(node_id, dest,
                lambda r, d=dest: on_answer(d, r.body.value, r.body.version),
                type='get', key=key)


def choose(answers):
    """Answer with the highest version (first one on equal versions)."""
    return max(answers, key=lambda a: a[2])


run(handle)