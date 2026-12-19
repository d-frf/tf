#!/usr/bin/env python3

# Lab 3, Part 2 & Part 3: CASPaxos with Forwarding and Batching (Point C).
# - Every server forwards client operations to n0.
# - n0 queues requests per key and runs one round at a time, applying all waiting operations in order.

import logging
from os import environ
from types import SimpleNamespace as sn
import sys, time
from json import dumps
from ms import reply, rpc, run

logging.getLogger().setLevel(logging.DEBUG)

def trace(event, **fields):
    record = dict(t=round(time.time(), 6), node=node_id, event=event, **fields)
    sys.stderr.write("TRACE " + dumps(record, default=vars) + "\n")
    sys.stderr.flush()

# Acceptor state per key:
acceptors = {}
seen = [0, ''] # highest ballot this node has seen

def see(ballot):
    global seen
    seen = max(seen, ballot)

def get_acceptor(key):
    if key not in acceptors:
        acceptors[key] = {
            'promised': [0, ''],
            'accepted_ballot': [0, ''],
            'value': None,
            'version': [0, '']
        }
    return acceptors[key]

def serve(body):
    key = body.key
    acc = get_acceptor(key)

    if body.type == 'get':
        return dict(type='get_ok', value=acc['value'], version=acc['version'])

    if body.type == 'prepare':
        see(body.ballot)
        if body.ballot >= acc['promised']:
            acc['promised'] = body.ballot
            trace('prepare_grant', key=key, ballot=body.ballot)
            return dict(
                type='prepare_ok',
                granted=True,
                ballot=body.ballot,
                accepted_ballot=acc['accepted_ballot'],
                value=acc['value'],
                version=acc['version']
            )
        trace('prepare_refuse', key=key, ballot=body.ballot, promised=acc['promised'])
        return dict(type='prepare_ok', granted=False, ballot=acc['promised'])

    if body.type == 'accept':
        see(body.ballot)
        if body.ballot >= acc['promised']:
            acc['promised'] = body.ballot
            acc['accepted_ballot'] = body.ballot
            acc['value'] = body.value
            acc['version'] = body.version
            trace('accept_stored', key=key, ballot=body.ballot, value=body.value, version=body.version)
            return dict(type='accept_ok', stored=True, ballot=body.ballot)
        trace('accept_refuse', key=key, ballot=body.ballot, promised=acc['promised'])
        return dict(type='accept_ok', stored=False, ballot=acc['promised'])

    return dict(type='error', code=99, text='unknown message type')

def quorum(q, done, **body):
    replies = []
    def collect(r):
        replies.append(r)
        if len(replies) == q:
            done(replies)
    collect(sn(**serve(sn(**body))))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: collect(m.body), **body)

# Queues and running state per key at n0
queues = {}
running = {}

def handle_client_request(request):
    key = request.body.key
    if key not in queues:
        queues[key] = []
        running[key] = False
    
    queues[key].append(request)
    if not running[key]:
        process_queue(key)

def process_queue(key):
    if not queues[key]:
        running[key] = False
        return
    
    running[key] = True
    batch = queues[key]
    queues[key] = []

    run_batch_paxos(key, batch)

def run_batch_paxos(key, batch):
    ballot = [seen[0] + 1, node_id]
    see(ballot)

    granted_replies = []
    refused_replies = []
    ended = []

    def on_prepare_replies(replies):
        for r in replies:
            if hasattr(r, 'ballot'):
                see(r.ballot)
            if getattr(r, 'granted', False):
                granted_replies.append(r)
            else:
                refused_replies.append(r)

        if ended:
            return

        if len(granted_replies) >= QR:
            highest_accepted = max(granted_replies, key=lambda r: r.accepted_ballot)
            adopt_value = highest_accepted.value
            adopt_version = highest_accepted.version

            # Trace the ballot and the value/version the coordinator continues from
            trace('continue', key=key, ballot=ballot, adopted_value=adopt_value, adopted_version=adopt_version, accepted_ballot=highest_accepted.accepted_ballot)

            curr_val = adopt_value
            curr_ver = adopt_version if adopt_version else [0, '']
            results = []

            # Apply all operations waiting in the batch in order
            for req in batch:
                b_type = req.body.type
                if b_type == 'read':
                    if curr_val is None:
                        results.append((req, dict(type='error', code=20, text='does not exist')))
                    else:
                        results.append((req, dict(type='read_ok', value=curr_val)))
                elif b_type == 'write':
                    new_val = req.body.value
                    v_num = curr_ver[0] if curr_ver else 0
                    curr_ver = [v_num + 1, node_id]
                    curr_val = new_val
                    results.append((req, dict(type='write_ok')))
                elif b_type == 'cas':
                    expected = getattr(req.body, 'from', None)
                    new_val = req.body.to
                    if curr_val is None:
                        results.append((req, dict(type='error', code=20, text='does not exist')))
                    elif curr_val != expected:
                        results.append((req, dict(type='error', code=22, text='does not match')))
                    else:
                        v_num = curr_ver[0] if curr_ver else 0
                        curr_ver = [v_num + 1, node_id]
                        curr_val = new_val
                        results.append((req, dict(type='cas_ok')))

            def on_accept_replies(acc_replies):
                stored_count = sum(1 for r in acc_replies if getattr(r, 'stored', False))
                if ended:
                    return
                ended.append(True)
                if stored_count >= QW:
                    for req, res in results:
                        reply(req, **res)
                else:
                    for req, res in results:
                        reply(req, type='error', code=11, text='temporarily unavailable')
                process_queue(key)

            quorum(QW, on_accept_replies, type='accept', key=key, value=curr_val, version=curr_ver, ballot=ballot)

        elif len(refused_replies) >= len(node_ids) - QR + 1:
            if ended:
                return
            ended.append(True)
            for req in batch:
                reply(req, type='error', code=11, text='key is locked / quorum unavailable')
            process_queue(key)

    quorum(QR, on_prepare_replies, type='prepare', key=key, ballot=ballot)

def handle(msg):
    global node_id, node_ids, QR, QW

    if msg.body.type == 'init':
        node_id = msg.body.node_id
        node_ids = msg.body.node_ids
        majority = len(node_ids) // 2 + 1
        QR = int(environ.get('QR', majority))
        QW = int(environ.get('QW', majority))
        reply(msg, type='init_ok')
    elif msg.body.type in ('read', 'write', 'cas'):
        if node_id != 'n0':
            body_dict = dict(type=msg.body.type, key=msg.body.key)
            if hasattr(msg.body, 'value'):
                body_dict['value'] = msg.body.value
            if hasattr(msg.body, 'from'):
                body_dict['from'] = getattr(msg.body, 'from')
            if hasattr(msg.body, 'to'):
                body_dict['to'] = msg.body.to
            def on_forward_reply(m):
                msg.body = m.body
                reply(msg)
            rpc(node_id, 'n0', on_forward_reply, **body_dict)
        else:
            handle_client_request(msg)
    elif msg.body.type in ('get', 'prepare', 'accept'):
        reply(msg, **serve(msg.body))
    else:
        logging.warning('unknown message type %s', msg.body.type)

run(handle)