#!/usr/bin/env python3

import logging
from os import environ
from types import SimpleNamespace as sn
from ms import reply, rpc, run, trace
from phase import phase

logging.getLogger().setLevel(logging.DEBUG)

kv = {}        # key -> [value, [number, node_id]]
locks = {}     # key -> ballot ([number, node_id])
max_ballot = 0

def see_ballot(b):
    global max_ballot
    if b and b[0] > max_ballot:
        max_ballot = b[0]

def serve(body):
    if body.type == 'get':
        value, version = kv.get(body.key, [None, [0, '']])
        return dict(type='get_ok', ok=True, value=value, version=version)

    if body.type == 'lock':
        see_ballot(body.ballot)
        holder = locks.get(body.key)
        if holder is None or holder <= body.ballot:
            locks[body.key] = body.ballot
            if holder is not None and holder < body.ballot:
                trace('lock_taken_over', key=body.key, ballot=body.ballot, previous=holder)
            else:
                trace('lock_granted', key=body.key, ballot=body.ballot)
            return dict(type='lock_ok', ok=True, ballot=body.ballot)
        else:
            return dict(type='lock_ok', ok=False, ballot=holder)

    if body.type == 'unlock':
        see_ballot(body.ballot)
        if locks.get(body.key) == body.ballot:
            del locks[body.key]
            trace('lock_released', key=body.key, ballot=body.ballot)
        return dict(type='unlock_ok', ok=True)

    if body.type == 'put':
        see_ballot(body.ballot)
        trace('put', key=body.key, value=body.value, version=body.version, ballot=body.ballot)
        if body.version > kv.get(body.key, [None, [0, '']])[1]:
            kv[body.key] = [body.value, body.version]
        return dict(type='put_ok', ok=True)

def unlock(key, ballot):
    serve(sn(type='unlock', key=key, ballot=ballot))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: None, type='unlock', key=key, ballot=ballot)

def locked(request, critical):
    global max_ballot
    max_ballot += 1
    key, ballot = request.body.key, [max_ballot, node_id]
    majority = len(node_ids) // 2 + 1

    def finish(**result):
        unlock(key, ballot)
        reply(request, **result)

    def on_granted(replies):
        trace('lock_quorum', key=key, ballot=ballot)
        critical(ballot, finish)

    def on_refused(replies):
        for r in replies:
            see_ballot(getattr(r, 'ballot', None))
        trace('lock_refused', key=key, ballot=ballot)
        unlock(key, ballot)
        reply(request, type='error', code=11, text='key is locked')

    phase(node_id, node_ids, majority, serve,
          dict(type='lock', key=key, ballot=ballot),
          on_granted, on_refused)

def read(request):
    def done(replies):
        best = max(replies, key=lambda r: r.version)
        trace('read', key=request.body.key, replies=[[r.value, r.version] for r in replies])
        if best.value is None:
            reply(request, type='error', code=20, text='does not exist')
        else:
            reply(request, type='read_ok', value=best.value)

    phase(node_id, node_ids, QR, serve,
          dict(type='get', key=request.body.key),
          done, lambda _: None)

def write(request):
    key, value = request.body.key, request.body.value

    def critical(ballot, finish):
        def put(replies):
            version = [max(r.version for r in replies)[0] + 1, node_id]
            trace('write', key=key, value=value, version=version, ballot=ballot)
            phase(node_id, node_ids, QW, serve,
                  dict(type='put', key=key, value=value, version=version, ballot=ballot),
                  lambda _: finish(type='write_ok'),
                  lambda _: None)

        phase(node_id, node_ids, QR, serve,
              dict(type='get', key=key),
              put, lambda _: None)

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
                phase(node_id, node_ids, QW, serve,
                      dict(type='put', key=key, value=new, version=version, ballot=ballot),
                      lambda _: finish(type='cas_ok'),
                      lambda _: None)

        phase(node_id, node_ids, QR, serve,
              dict(type='get', key=key),
              put, lambda _: None)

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