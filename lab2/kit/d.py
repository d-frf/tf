#!/usr/bin/env python3

# Lab 2, Part 3 -- quorum key-value store with CAS support.
# Fixed with Deterministic LWW (Total Ordering via Node ID tie-breaker)

import logging
from os import environ
from ms import reply, rpc, run, trace

logging.getLogger().setLevel(logging.INFO)

QR = int(environ.get('QR', '2'))
QW = int(environ.get('QW', '2'))

node_id = None
node_ids = []
# store: key -> (value, version_num, writer_node_id)
store = {}


def get_entry(key):
    return store.get(key, (None, 0, ""))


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
        start_cas(msg)

    # --- requests between servers ---------------------------------------
    elif t == 'put':
        apply_put(msg.body.key, msg.body.value, msg.body.version, msg.body.writer)
        reply(msg, type='put_ok')
    elif t == 'get':
        value, version, writer = get_entry(msg.body.key)
        reply(msg, type='get_ok', value=value, version=version, writer=writer)

    else:
        logging.warning('unknown message type %s', t)


def apply_put(key, value, version, writer):
    """Store (value, version, writer) only if (version, writer) is strictly higher."""
    _, current_ver, current_writer = get_entry(key)
    
    applied = (version, writer) > (current_ver, current_writer)
    
    trace('put_compare', key=key, value=value, incoming=version,
          writer=writer, current=current_ver, applied=applied)
          
    if applied:
        store[key] = (value, version, writer)


# --- write: create version, send to all, reply after QW acks -----------

def start_write(req):
    key, value = req.body.key, req.body.value
    version = get_entry(key)[1] + 1
    writer = node_id

    trace('version_created', key=key, value=value, version=version, writer=writer, client=req.src)

    op = {'acks': 0, 'done': False}

    def on_ack(_r=None):
        op['acks'] += 1
        if not op['done'] and op['acks'] >= QW:
            op['done'] = True
            trace('write_done', key=key, value=value, version=version, writer=writer, acks=op['acks'])
            reply(req, type='write_ok')

    for dest in node_ids:
        if dest == node_id:
            apply_put(key, value, version, writer)
            on_ack()
        else:
            rpc(node_id, dest, on_ack,
                type='put', key=key, value=value, version=version, writer=writer)


# --- read: ask all, reply after QR answers with the highest (version, writer) -----

def start_read(req):
    key = req.body.key
    op = {'answers': [], 'done': False}  # list of (server, value, version, writer)

    def on_answer(server, value, version, writer):
        op['answers'].append((server, value, version, writer))
        if not op['done'] and len(op['answers']) >= QR:
            op['done'] = True
            server, value, version, writer = choose(op['answers'])
            trace('read_done', key=key, answers=op['answers'],
                  chosen=value, version=version, writer=writer, from_server=server)
            if value is None:
                reply(req, type='error', code=20, text='key does not exist')
            else:
                reply(req, type='read_ok', value=value)

    for dest in node_ids:
        if dest == node_id:
            value, version, writer = get_entry(key)
            on_answer(node_id, value, version, writer)
        else:
            rpc(node_id, dest,
                lambda r, d=dest: on_answer(d, r.body.value, r.body.version, r.body.writer),
                type='get', key=key)


# --- cas: read quorum, compare, write quorum ---------------------------

def start_cas(req):
    key = req.body.key
    # 'from' é palavra reservada em Python; getattr evita o erro de sintaxe e de indexação
    from_val = getattr(req.body, 'from', getattr(req.body, 'from_', None))
    to_val = req.body.to
    
    op = {'answers': [], 'done': False}

    def on_read_answer(server, value, version, writer):
        op['answers'].append((server, value, version, writer))
        if not op['done'] and len(op['answers']) >= QR:
            op['done'] = True
            _, read_val, max_ver, _ = choose(op['answers'])
            
            # Log trace of CAS read
            trace('cas_read', key=key, read=read_val, expected=from_val, to=to_val, client=req.src)

            # Compare expected vs read value
            if read_val != from_val:
                reply(req, type='error', code=22, text='precondition failed')
                return

            # Perform quorum write phase
            new_version = max_ver + 1
            writer = node_id
            write_op = {'acks': 0, 'done': False}

            def on_write_ack(_r=None):
                write_op['acks'] += 1
                if not write_op['done'] and write_op['acks'] >= QW:
                    write_op['done'] = True
                    trace('cas_write_done', key=key, value=to_val, version=new_version, writer=writer)
                    reply(req, type='cas_ok')

            for dest in node_ids:
                if dest == node_id:
                    apply_put(key, to_val, new_version, writer)
                    on_write_ack()
                else:
                    rpc(node_id, dest, on_write_ack,
                        type='put', key=key, value=to_val, version=new_version, writer=writer)

    for dest in node_ids:
        if dest == node_id:
            value, version, writer = get_entry(key)
            on_read_answer(node_id, value, version, writer)
        else:
            rpc(node_id, dest,
                lambda r, d=dest: on_read_answer(d, r.body.value, r.body.version, r.body.writer),
                type='get', key=key)


def choose(answers):
    """Answer with the highest (version, writer) pair."""
    return max(answers, key=lambda a: (a[2], a[3]))


run(handle)