#!/usr/bin/env python3

# Lab 2, Part 3 -- Quorum key-value store with CAS and Quorum Locking support.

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

# locks: key -> owner_tx_id (None se desbloqueada)
locks = {}
tx_counter = 0


def get_entry(key):
    return store.get(key, (None, 0, ""))


def get_lock_quorum():
    """Calcula a maioria estrita necessária para o quórum de bloqueio."""
    return (len(node_ids) // 2) + 1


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

    # --- internal locking requests --------------------------------------
    elif t == 'acquire_lock':
        handle_acquire_lock(msg)
    elif t == 'release_lock':
        handle_release_lock(msg)

    # --- requests between servers ---------------------------------------
    elif t == 'put':
        apply_put(msg.body.key, msg.body.value, msg.body.version, msg.body.writer)
        reply(msg, type='put_ok')
    elif t == 'get':
        value, version, writer = get_entry(msg.body.key)
        reply(msg, type='get_ok', value=value, version=version, writer=writer)

    else:
        logging.warning('unknown message type %s', t)


# --- Lock Handlers (Local State) ---------------------------------------

def handle_acquire_lock(msg):
    key = msg.body.key
    tx_id = msg.body.tx_id
    
    current_owner = locks.get(key, None)
    if current_owner is None or current_owner == tx_id:
        locks[key] = tx_id
        reply(msg, type='lock_ok', key=key, tx_id=tx_id)
    else:
        reply(msg, type='lock_denied', key=key, tx_id=tx_id)


def handle_release_lock(msg):
    key = msg.body.key
    tx_id = msg.body.tx_id
    
    if locks.get(key) == tx_id:
        locks[key] = None
    reply(msg, type='unlock_ok', key=key)


def broadcast_release_lock(key, tx_id, acquired_nodes):
    """Liberta o bloqueio em todos os nós onde foi adquirido."""
    for dest in acquired_nodes:
        if dest == node_id:
            if locks.get(key) == tx_id:
                locks[key] = None
        else:
            rpc(node_id, dest, lambda r: None, type='release_lock', key=key, tx_id=tx_id)


def apply_put(key, value, version, writer):
    """Store (value, version, writer) se (version, writer) for estritamente superior."""
    _, current_ver, current_writer = get_entry(key)
    applied = (version, writer) > (current_ver, current_writer)
    
    trace('put_compare', key=key, value=value, incoming=version,
          writer=writer, current=current_ver, applied=applied)
          
    if applied:
        store[key] = (value, version, writer)


# --- Quorum Lock Phase Helper -----------------------------------------

def acquire_quorum_lock(key, on_success, on_failure):
    global tx_counter
    tx_counter += 1
    tx_id = f"{node_id}_{tx_counter}"
    QL = get_lock_quorum()

    state = {
        'acks': 0,
        'nacks': 0,
        'done': False,
        'acquired_nodes': []
    }

    def on_lock_res(dest, ok):
        if state['done']:
            if ok:
                # Se respondeu OK após a decisão, cancela/liberta imediatamente
                broadcast_release_lock(key, tx_id, [dest])
            return

        if ok:
            state['acks'] += 1
            state['acquired_nodes'].append(dest)
        else:
            state['nacks'] += 1

        if not state['done'] and state['acks'] >= QL:
            state['done'] = True
            on_success(tx_id, state['acquired_nodes'])
            
        elif not state['done'] and (state['nacks'] > len(node_ids) - QL):
            state['done'] = True
            # Liberta bloqueios parciais em caso de falha
            broadcast_release_lock(key, tx_id, state['acquired_nodes'])
            on_failure()

    for dest in node_ids:
        if dest == node_id:
            current_owner = locks.get(key, None)
            if current_owner is None or current_owner == tx_id:
                locks[key] = tx_id
                on_lock_res(node_id, True)
            else:
                on_lock_res(node_id, False)
        else:
            rpc(node_id, dest,
                lambda r, d=dest: on_lock_res(d, r.body.type == 'lock_ok'),
                type='acquire_lock', key=key, tx_id=tx_id)


# --- write -------------------------------------------------------------

def start_write(req):
    key, value = req.body.key, req.body.value

    def on_lock_acquired(tx_id, acquired_nodes):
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
                broadcast_release_lock(key, tx_id, acquired_nodes)

        for dest in node_ids:
            if dest == node_id:
                apply_put(key, value, version, writer)
                on_ack()
            else:
                rpc(node_id, dest, on_ack,
                    type='put', key=key, value=value, version=version, writer=writer)

    def on_lock_failed():
        reply(req, type='error', code=22, text='lock contention failure')

    acquire_quorum_lock(key, on_lock_acquired, on_lock_failed)


# --- read --------------------------------------------------------------

def start_read(req):
    key = req.body.key
    op = {'answers': [], 'done': False}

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


# --- cas ---------------------------------------------------------------

def start_cas(req):
    key = req.body.key
    from_val = getattr(req.body, 'from', getattr(req.body, 'from_', None))
    to_val = req.body.to

    def on_lock_acquired(tx_id, acquired_nodes):
        op = {'answers': [], 'done': False}

        def on_read_answer(server, value, version, writer):
            op['answers'].append((server, value, version, writer))
            if not op['done'] and len(op['answers']) >= QR:
                op['done'] = True
                _, read_val, max_ver, _ = choose(op['answers'])
                
                trace('cas_read', key=key, read=read_val, expected=from_val, to=to_val, client=req.src)

                # Comparar valor lido com o esperado
                if read_val != from_val:
                    reply(req, type='error', code=22, text='precondition failed')
                    broadcast_release_lock(key, tx_id, acquired_nodes)
                    return

                # Fase de Escrita por Quórum
                new_version = max_ver + 1
                writer = node_id
                write_op = {'acks': 0, 'done': False}

                def on_write_ack(_r=None):
                    write_op['acks'] += 1
                    if not write_op['done'] and write_op['acks'] >= QW:
                        write_op['done'] = True
                        trace('cas_write_done', key=key, value=to_val, version=new_version, writer=writer)
                        reply(req, type='cas_ok')
                        broadcast_release_lock(key, tx_id, acquired_nodes)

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

    def on_lock_failed():
        reply(req, type='error', code=22, text='lock contention failure')

    acquire_quorum_lock(key, on_lock_acquired, on_lock_failed)


def choose(answers):
    """Seleta a resposta com o maior par (version, writer)."""
    return max(answers, key=lambda a: (a[2], a[3]))


run(handle)