#!/usr/bin/env python3

# Lab 2, Part 2 -- quorum key-value store ("agree on the newest").
#
# Design (Part 2, Question 2):
#   - Each server stores, for each key: (value, seq, writer_id).
#   - Version identifier: pair (seq, writer_id) compared lexicographically.
#   - write: the receiving server first queries all servers for their current
#     version of the key (read phase). Upon receiving Qr answers, it finds the
#     highest version (max_seq, _), creates a new version (max_seq + 1, client_id),
#     and sends a put message to all servers. Replies write_ok after Qw acks.
#   - read: the receiving server asks all servers for their tuple (value, seq, writer_id)
#     and replies after Qr answers with the value corresponding to the highest (seq, writer_id).
#   - cas: error 10 (not supported).

import logging
from os import environ
from ms import reply, rpc, run, trace

logging.getLogger().setLevel(logging.INFO)

QR = int(environ.get('QR', '2'))
QW = int(environ.get('QW', '2'))

node_id = None
node_ids = []
# key -> (value, seq, writer_id)
store = {}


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
        k = msg.body.key
        val = msg.body.value
        seq = msg.body.seq
        writer = msg.body.writer_id
        
        updated = update_store(k, val, seq, writer)
        reply(msg, type='put_ok', updated=updated)

    elif t == 'get':
        entry = store.get(msg.body.key, (None, 0, ""))
        reply(msg, type='get_ok', value=entry[0], seq=entry[1], writer_id=entry[2])

    else:
        logging.warning('unknown message type %s', t)


def update_store(key, val, seq, writer):
    """Updates local store only if the incoming (seq, writer) is strictly higher."""
    curr_val, curr_seq, curr_writer = store.get(key, (None, 0, ""))
    
    # Trace de comparação ao tentar aplicar a escrita localmente
    trace('version_compared', key=key, incoming=(seq, writer), current=(curr_seq, curr_writer))
    
    if (seq, writer) > (curr_seq, curr_writer):
        store[key] = (val, seq, writer)
        return True
    return False


# --- write: 1. read current version -> 2. create version -> 3. put QW -------

def start_write(req):
    key, value = req.body.key, req.body.value
    client_id = req.src
    
    read_op = {'answers': [], 'done': False}
    trace('write_start', key=key, value=value, client=client_id)

    def on_get_answer(seq, writer):
        read_op['answers'].append((seq, writer))
        if not read_op['done'] and len(read_op['answers']) >= QR:
            read_op['done'] = True
            
            # Encontra a versão máxima entre as respostas recebidas do quorum
            max_seq, _ = max(read_op['answers'], key=lambda item: (item[0], item[1]))
            
            # Criar a nova versão: (max_seq + 1, client_id)
            new_seq = max_seq + 1
            new_version = (new_seq, client_id)
            trace('version_created', key=key, value=value, version=new_version)
            
            # Fase 2: enviar put a todos os nós
            broadcast_put(req, key, value, new_seq, client_id)

    # Fase 1: consultar quorum para descobrir maior versão existente
    for dest in node_ids:
        if dest == node_id:
            entry = store.get(key, (None, 0, ""))
            on_get_answer(entry[1], entry[2])
        else:
            rpc(node_id, dest, 
                lambda r: on_get_answer(r.body.seq, r.body.writer_id), 
                type='get', key=key)


def broadcast_put(req, key, value, seq, writer_id):
    write_op = {'acks': 0, 'done': False}

    def on_ack(_r=None):
        write_op['acks'] += 1
        if not write_op['done'] and write_op['acks'] >= QW:
            write_op['done'] = True
            trace('write_done', key=key, value=value, version=(seq, writer_id), acks=write_op['acks'])
            reply(req, type='write_ok')

    for dest in node_ids:
        if dest == node_id:
            update_store(key, value, seq, writer_id)
            on_ack()
        else:
            rpc(node_id, dest, on_ack, 
                type='put', key=key, value=value, seq=seq, writer_id=writer_id)


# --- read: ask all, reply after QR answers with highest version ------------

def start_read(req):
    key = req.body.key
    op = {'answers': [], 'done': False}  # list of (server, value, seq, writer_id)

    def on_answer(server, value, seq, writer_id):
        op['answers'].append((server, value, seq, writer_id))
        if not op['done'] and len(op['answers']) >= QR:
            op['done'] = True
            chosen_val, chosen_version = choose(key, op['answers'])
            trace('read_done', key=key, answers=op['answers'], chosen_value=chosen_val, chosen_version=chosen_version)
            
            if chosen_val is None:
                reply(req, type='error', code=20, text='key does not exist')
            else:
                reply(req, type='read_ok', value=chosen_val)

    for dest in node_ids:
        if dest == node_id:
            entry = store.get(key, (None, 0, ""))
            on_answer(node_id, entry[0], entry[1], entry[2])
        else:
            rpc(node_id, dest, 
                lambda r, d=dest: on_answer(d, r.body.value, r.body.seq, r.body.writer_id),
                type='get', key=key)


def choose(key, answers):
    """Escolhe o valor correspondente à maior versão (seq, writer_id)."""
    # Filtra valores inexistentes se necessário, mas mantendo a ordenação por (seq, writer_id)
    valid_answers = [ans for ans in answers if ans[1] is not None]
    
    if not valid_answers:
        return None, (0, "")

    best_server, best_val, best_seq, best_writer = max(
        valid_answers, 
        key=lambda ans: (ans[2], ans[3])
    )
    
    trace('version_compared', key=key, chosen=(best_seq, best_writer), from_server=best_server)
    return best_val, (best_seq, best_writer)


if __name__ == '__main__':
    run(handle)