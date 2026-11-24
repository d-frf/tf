#!/usr/bin/env python3

# Lab 3, Part 2: CASPaxos implementation.
# Each server maintains Paxos acceptor state per key:
# - promised: highest ballot seen for prepare
# - accepted_ballot: ballot of the last accepted value
# - value & version: the last accepted state
# Each operation runs a round of Paxos (Phase 1: prepare, Phase 2: accept).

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
# key -> { 'promised': [0, ''], 'accepted_ballot': [0, ''], 'value': None, 'version': [0, ''] }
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

def paxos_round(request, operation_callback):
    """
    Executes a full 2-phase CASPaxos round:
    Phase 1: Prepare (Quorum QR) -> Adopt value with highest accepted_ballot -> Apply op -> Phase 2: Accept (Quorum QW).
    """
    key = request.body.key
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
            # Phase 1 succeeded: find the value with the highest accepted_ballot among promises
            highest_accepted = max(granted_replies, key=lambda r: r.accepted_ballot)
            
            adopt_value = highest_accepted.value
            adopt_version = highest_accepted.version
            
            # TRACE: log the ballot and the value/version the coordinator continues from
            trace('continue', key=key, ballot=ballot, adopted_value=adopt_value, adopted_version=adopt_version, accepted_ballot=highest_accepted.accepted_ballot)

            # Apply the operation to the adopted value
            operation_callback(ballot, adopt_value, adopt_version, finish_paxos)
        elif len(refused_replies) >= len(node_ids) - QR + 1:
            ended.append(True)
            trace('prepare_refused', key=key, ballot=ballot)
            reply(request, type='error', code=11, text='key is locked / quorum unavailable')

    def finish_paxos(success, **result):
        if ended:
            return
        ended.append(True)
        if success:
            reply(request, **result)
        else:
            reply(request, **result)

    # Launch Phase 1: Prepare
    quorum(QR, on_prepare_replies, type='prepare', key=key, ballot=ballot)

def read(request):
    def operation(ballot, value, version, finish):
        # Read operation does not need Phase 2 if we just return the adopted value from Phase 1,
        # or we can commit it. In CASPaxos, reading the highest accepted value across QR promises is linearizable.
        if value is None:
            finish(True, type='error', code=20, text='does not exist')
        else:
            finish(True, type='read_ok', value=value)

    paxos_round(request, operation)

def write(request):
    key, new_val = request.body.key, request.body.value

    def operation(ballot, value, version, finish):
        # Compute new version incrementing the major version component
        v_num = version[0] if version else 0
        new_version = [v_num + 1, node_id]

        def on_accept_replies(replies):
            stored_count = sum(1 for r in replies if getattr(r, 'stored', False))
            if stored_count >= QW:
                trace('write_committed', key=key, ballot=ballot, value=new_val, version=new_version)
                finish(True, type='write_ok')
            else:
                trace('write_failed', key=key, ballot=ballot)
                finish(False, type='error', code=11, text='temporarily unavailable')

        # Launch Phase 2: Accept
        quorum(QW, on_accept_replies, type='accept', key=key, value=new_val, version=new_version, ballot=ballot)

    paxos_round(request, operation)

def cas(request):
    key, expected, new_val = request.body.key, getattr(request.body, 'from', None), request.body.to

    def operation(ballot, value, version, finish):
        if value is None:
            finish(True, type='error', code=20, text='does not exist')
        elif value != expected:
            finish(True, type='error', code=22, text='does not match')
        else:
            v_num = version[0] if version else 0
            new_version = [v_num + 1, node_id]

            def on_accept_replies(replies):
                stored_count = sum(1 for r in replies if getattr(r, 'stored', False))
                if stored_count >= QW:
                    trace('cas_committed', key=key, ballot=ballot, value=new_val, version=new_version)
                    finish(True, type='cas_ok')
                else:
                    trace('cas_failed', key=key, ballot=ballot)
                    finish(False, type='error', code=11, text='temporarily unavailable')

            quorum(QW, on_accept_replies, type='accept', key=key, value=new_val, version=new_version, ballot=ballot)

    paxos_round(request, operation)

def handle(msg):
    global node_id, node_ids, QR, QW

    if msg.body.type == 'init':
        node_id = msg.body.node_id
        node_ids = msg.body.node_ids
        majority = len(node_ids) // 2 + 1
        QR = int(environ.get('QR', majority))
        QW = int(environ.get('QW', majority))
        reply(msg, type='init_ok')
    elif msg.body.type == 'read':
        read(msg)
    elif msg.body.type == 'write':
        write(msg)
    elif msg.body.type == 'cas':
        cas(msg)
    elif msg.body.type in ('get', 'prepare', 'accept'):
        reply(msg, **serve(msg.body))
    else:
        logging.warning('unknown message type %s', msg.body.type)

run(handle)