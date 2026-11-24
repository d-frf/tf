#!/usr/bin/env python3

# Lab 3, Part 1: the Lab 2 lock (lock.py), taken over by higher ballots.
# A lock request carries a ballot [number, node id], with a number higher than any
# ballot this node has seen. A server grants the lock if the key is free, already held
# by that ballot, or held by a lower ballot (which loses it); a refusal carries the
# ballot that holds the lock. Unlock releases only if still held by the same ballot.
# Puts keep their Lab 2 version and also carry the ballot of their lock (servers do not
# look at it). Reads do not lock. Nothing else changed from lock.py.

import logging
from os import environ
from types import SimpleNamespace as sn
import sys, time
from json import dumps
from ms import reply, rpc, run

logging.getLogger().setLevel(logging.DEBUG)

def trace(event, **fields):
    # Same output as ms.trace, but written in one call: print() writes the line and the
    # newline separately, and the logging of the reader thread can land in between,
    # which breaks timeline.py.
    record = dict(t=round(time.time(), 6), node=node_id, event=event, **fields)
    sys.stderr.write("TRACE " + dumps(record, default=vars) + "\n")
    sys.stderr.flush()

kv = {}        # key -> [value, [number, node id]]
locks = {}     # key -> ballot [number, node id] that holds the lock
seen = [0, ''] # highest ballot this node has seen (in lock requests, refusals and puts)

def see(ballot):
    global seen
    seen = max(seen, ballot)

def serve(body):
    if body.type == 'get':
        value, version = kv.get(body.key, [None, [0, '']])
        return dict(type='get_ok', value=value, version=version)
    if body.type == 'lock':
        see(body.ballot)
        holder = locks.get(body.key)
        if holder is None or holder <= body.ballot:
            if holder is not None and holder < body.ballot:
                trace('lock_takeover', key=body.key, ballot=body.ballot, lost=holder)
            elif holder is None:
                trace('lock_grant', key=body.key, ballot=body.ballot)
            locks[body.key] = body.ballot
            return dict(type='lock_ok', granted=True, ballot=body.ballot)
        trace('lock_refuse', key=body.key, ballot=body.ballot, holder=holder)
        return dict(type='lock_ok', granted=False, ballot=holder)
    if body.type == 'unlock':
        if locks.get(body.key) == body.ballot:
            del locks[body.key]
            trace('lock_release', key=body.key, ballot=body.ballot)
        return dict(type='unlock_ok')
    # put: the ballot is carried and traced, but does not decide anything
    see(body.ballot)
    stored = body.version > kv.get(body.key, [None, [0, '']])[1]
    if stored:
        kv[body.key] = [body.value, body.version]
    trace('put', key=body.key, value=body.value, version=body.version,
          ballot=body.ballot, holder=locks.get(body.key), stored=stored)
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

def unlock(key, ballot):
    serve(sn(type='unlock', key=key, ballot=ballot))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: None, type='unlock', key=key, ballot=ballot)

def locked(request, critical):
    # Run critical(ballot, finish) holding the lock on the request's key with a new ballot;
    # finish(**result) unlocks and replies.
    key, ballot = request.body.key, [seen[0] + 1, node_id]
    see(ballot)
    granted, refused, ended = [], [], []
    def finish(**result):
        ended.append(True)
        unlock(key, ballot)
        trace('unlock', key=key, ballot=ballot)
        reply(request, **result)
    def collect(r):
        see(r.ballot)                 # a refusal carries the ballot that holds the lock
        (granted if r.granted else refused).append(r)
        if ended:
            if r.granted:
                unlock(key, ballot)   # a grant that arrived after the unlock
        elif r.granted and len(granted) == QW:   # only on the grant that reaches QW
            trace('lock', key=key, ballot=ballot)
            critical(ballot, finish)
        elif not r.granted and len(refused) == len(node_ids) - QW + 1:
            trace('lock_refused', key=key, ballot=ballot, holders=[r.ballot for r in refused])
            ended.append(True)
            unlock(key, ballot)
            reply(request, type='error', code=11, text='key is locked')
    collect(sn(**serve(sn(type='lock', key=key, ballot=ballot))))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: collect(m.body), type='lock', key=key, ballot=ballot)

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
    def critical(ballot, finish):
        def put(replies):
            version = [max(r.version for r in replies)[0] + 1, node_id]
            trace('write', key=key, value=value, version=version, ballot=ballot)
            quorum(QW, lambda replies: finish(type='write_ok'),
                   type='put', key=key, value=value, version=version, ballot=ballot)
        quorum(QR, put, type='get', key=key)
    locked(request, critical)

def cas(request):
    key, expected, new = request.body.key, getattr(request.body, 'from'), request.body.to
    def critical(ballot, finish):
        def put(replies):
            best = max(replies, key=lambda r: r.version)
            if best.value is None:
                finish(type='error', code=20, text='does not exist')
            elif best.value != expected:
                finish(type='error', code=22, text='does not match')
            else:
                version = [best.version[0] + 1, node_id]
                trace('cas', key=key, read=best.value, value=new, version=version, ballot=ballot)
                quorum(QW, lambda replies: finish(type='cas_ok'),
                       type='put', key=key, value=new, version=version, ballot=ballot)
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