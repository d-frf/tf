#!/usr/bin/env python3

# Part 4: write and cas lock the key at QW servers (2*QW > N, so at most one holder).
# A server grants a lock only if the key is free; the coordinator gives up (error 11)
# when too many servers refused for QW grants to be possible, and unlocks everywhere.
# Reads do not lock. A coordinator that crashes while holding a lock blocks the key.

import logging
from os import environ
from types import SimpleNamespace as sn
from ms import reply, rpc, run, trace

logging.getLogger().setLevel(logging.DEBUG)

kv = {}        # key -> [value, [number, node id]]
locks = {}     # key -> owner
ops = 0

def serve(body):
    if body.type == 'get':
        value, version = kv.get(body.key, [None, [0, '']])
        return dict(type='get_ok', value=value, version=version)
    if body.type == 'lock':
        granted = locks.setdefault(body.key, body.owner) == body.owner
        return dict(type='lock_ok', granted=granted)
    if body.type == 'unlock':
        if locks.get(body.key) == body.owner:
            del locks[body.key]
        return dict(type='unlock_ok')
    if body.version > kv.get(body.key, [None, [0, '']])[1]:
        kv[body.key] = [body.value, body.version]
    return dict(type='put_ok')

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

def unlock(key, owner):
    serve(sn(type='unlock', key=key, owner=owner))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: None, type='unlock', key=key, owner=owner)

def locked(request, critical):
    # Run critical(finish) holding the lock on the request's key; finish(**result) unlocks and replies.
    global ops
    ops += 1
    key, owner = request.body.key, [node_id, ops]
    granted, refused, ended = [], [], []
    def finish(**result):
        ended.append(True)
        unlock(key, owner)
        trace('unlock', key=key, owner=owner)
        reply(request, **result)
    def collect(r):
        (granted if r.granted else refused).append(r)
        if ended:
            if r.granted:
                unlock(key, owner)    # a grant that arrived after the unlock
        elif len(granted) == QW:
            trace('lock', key=key, owner=owner)
            critical(finish)
        elif len(refused) == len(node_ids) - QW + 1:
            trace('lock_refused', key=key, owner=owner)
            ended.append(True)
            unlock(key, owner)
            reply(request, type='error', code=11, text='key is locked')
    collect(sn(**serve(sn(type='lock', key=key, owner=owner))))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: collect(m.body), type='lock', key=key, owner=owner)

def read(request):
    def done(replies):
        best = max(replies, key=lambda r: r.version)
        trace('read', key=request.body.key, replies=[[r.value, r.version] for r in replies])
        if best.value is None:
            reply(request, type='error', code=20, text='does not exist')
        else:
            reply(request, type='read_ok', value=best.value)
    quorum(QR, done, type='get', key=request.body.key)

def write(request):
    key, value = request.body.key, request.body.value
    def critical(finish):
        def put(replies):
            version = [max(r.version for r in replies)[0] + 1, node_id]
            trace('write', key=key, value=value, version=version)
            quorum(QW, lambda replies: finish(type='write_ok'),
                   type='put', key=key, value=value, version=version)
        quorum(QR, put, type='get', key=key)
    locked(request, critical)

def cas(request):
    key, expected, new = request.body.key, getattr(request.body, 'from'), request.body.to
    def critical(finish):
        def put(replies):
            best = max(replies, key=lambda r: r.version)
            if best.value is None:
                finish(type='error', code=20, text='does not exist')
            elif best.value != expected:
                finish(type='error', code=22, text='does not match')
            else:
                version = [best.version[0] + 1, node_id]
                trace('cas', key=key, read=best.value, value=new, version=version)
                quorum(QW, lambda replies: finish(type='cas_ok'),
                       type='put', key=key, value=new, version=version)
        quorum(QR, put, type='get', key=key)
    locked(request, critical)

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
    elif msg.body.type in ('get', 'put', 'lock', 'unlock'):
        reply(msg, **serve(msg.body))
    else:
        logging.warning('unknown message type %s', msg.body.type)

run(handle)
