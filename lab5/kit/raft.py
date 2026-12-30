#!/usr/bin/env python3

# Lab 4 reference: a linearizable key-value store (lin-kv) on Raft.
#
# One log of operations for all keys. A leader is elected for a term with a
# majority of votes (the term is the ballot, a vote is a promise), and then
# replicates its log with append_entries (phase 2 only). An entry is committed
# once a majority stores it and it belongs to the leader's current term; every
# node applies committed entries in order to its copy of the store. Clients may
# contact any node: followers forward operations to the leader they know.
#
# Switches (each turns one rule off):
#   NO_UPTODATE=1    voters grant votes without checking that the candidate's
#                    log is at least as up to date as theirs
#   COUNT_OLD=1      the leader commits any entry stored by a majority, also
#                    entries from earlier terms (Figure 8 of the Raft paper)
#   LOCAL_READS=1    the leader answers reads from its own store, without
#                    going through the log
#   FIXED_TIMEOUT=1  every node uses the same election timeout (no randomness)
#
# Trace events: candidate, leader, follower (term changes), commit,
# overwrite (a node replaces entries of its log), and lost (it replaces an
# entry it had already committed: a safety violation).

import logging
import random
import time
from os import environ
from ms import every, reply, rpc, run, trace

logging.getLogger().setLevel(logging.DEBUG)

NO_UPTODATE = environ.get('NO_UPTODATE', '')
COUNT_OLD = environ.get('COUNT_OLD', '')
LOCAL_READS = environ.get('LOCAL_READS', '')
FIXED_TIMEOUT = environ.get('FIXED_TIMEOUT', '')

HEARTBEAT = 0.05                 # seconds between append_entries from the leader
ELECTION = (0.3, 0.6)            # election timeout range
BATCH = 100                      # maximum entries per append_entries

node_id, node_ids, majority = None, [], 0

# Raft state (would be persisted to disk in a real system: term, voted_for, log)
term = 0
voted_for = None
log = [[0, None]]                # entries [term, op]; index 0 is a sentinel
commit_index = 0
last_applied = 0
store = {}                       # the state machine: key -> value

role = 'follower'
leader = None                    # the leader we know for this term
deadline = 0                     # election deadline (followers and candidates)
votes = set()
next_index, match_index = {}, {}
pending = {}                     # index -> [term, respond]: clients waiting at this node

def election_timeout():
    return ELECTION[0] if FIXED_TIMEOUT else random.uniform(*ELECTION)

def reset_deadline():
    global deadline
    deadline = time.monotonic() + election_timeout()

def last():
    return len(log) - 1, log[-1][0]

def become_follower(new_term, new_leader=None):
    global term, voted_for, role, leader
    if new_term > term:
        term, voted_for = new_term, None
    if role != 'follower':
        trace('follower', term=term)
    role, leader = 'follower', new_leader

def become_candidate():
    global term, voted_for, role, leader, votes
    term += 1
    voted_for, role, leader, votes = node_id, 'candidate', None, {node_id}
    reset_deadline()
    trace('candidate', term=term)
    index, last_term = last()
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, on_vote, type='request_vote', term=term,
                last_log_index=index, last_log_term=last_term)

def on_vote(msg):
    r = msg.body
    if r.term > term:
        become_follower(r.term)
    elif role == 'candidate' and r.term == term and r.granted:
        votes.add(msg.src)
        if len(votes) >= majority:
            become_leader()

def become_leader():
    global role, leader
    role, leader = 'leader', node_id
    trace('leader', term=term, log_length=len(log))
    for n in node_ids:
        next_index[n], match_index[n] = len(log), 0
    match_index[node_id] = len(log) - 1
    replicate()

def request_vote(body):
    global voted_for
    if body.term > term:
        become_follower(body.term)
    index, last_term = last()
    up_to_date = (body.last_log_term, body.last_log_index) >= (last_term, index)
    granted = (body.term == term and voted_for in (None, body.src_id)
               and (up_to_date or NO_UPTODATE))
    if granted:
        voted_for = body.src_id
        reset_deadline()
    return dict(type='request_vote_ok', term=term, granted=granted)

def replicate():
    for dest in node_ids:
        if dest == node_id:
            continue
        prev = next_index[dest] - 1
        entries = log[prev + 1:prev + 1 + BATCH]
        rpc(node_id, dest, on_append, type='append_entries', term=term,
            prev_log_index=prev, prev_log_term=log[prev][0], entries=entries,
            leader_commit=commit_index)

def on_append(msg):
    r = msg.body
    if r.term > term:
        become_follower(r.term)
        return
    if role != 'leader' or r.term != term:
        return
    if r.success:
        match_index[msg.src] = max(match_index[msg.src], r.match)
        next_index[msg.src] = match_index[msg.src] + 1
        advance_commit()
    else:
        next_index[msg.src] = max(1, min(next_index[msg.src] - 1, r.hint))

def append_entries(msg):
    body = msg.body
    # Verifica o termo
    if body.term < term:
        return dict(type='append_entries_ok', term=term, success=False, hint=0)

    become_follower(body.term, msg.src)
    reset_deadline()
    
    prev = body.prev_log_index

    if prev >= len(log) or log[prev][0] != body.prev_log_term:
        return dict(type='append_entries_ok', term=term, success=False,
                    hint=min(prev, len(log) - 1))
                    
    for i, entry in enumerate(body.entries):
        index = prev + 1 + i
        if index < len(log) and log[index][0] != entry[0]:
            trace('overwrite', index=index, old=log[index], new=entry,
                  commit_index=commit_index)
            if index <= commit_index:
                trace('lost', index=index, old=log[index], new=entry,
                      commit_index=commit_index)
            del log[index:]
        if index >= len(log):
            log.append(list(entry))
            
    match = prev + len(body.entries)
    set_commit(min(body.leader_commit, match))
    return dict(type='append_entries_ok', term=term, success=True, match=match)

def advance_commit():
    for n in range(len(log) - 1, commit_index, -1):
        stored = sum(1 for m in node_ids if match_index[m] >= n)
        if stored >= majority and (COUNT_OLD or log[n][0] == term):
            set_commit(n)
            return

def set_commit(n):
    global commit_index
    if n > commit_index:
        commit_index = n
        trace('commit', index=n, term=log[n][0])
        apply()

def apply():
    global last_applied
    while last_applied < commit_index:
        last_applied += 1
        entry_term, op = log[last_applied]
        result = execute(op)
        waiting = pending.pop(last_applied, None)
        if waiting:
            wanted_term, respond = waiting
            if wanted_term == entry_term:
                respond(**result)
            else:
                # Another entry took this index: our operation was never applied.
                respond(type='error', code=11, text='not committed')

def execute(op):
    kind, key, a, b = op
    current = store.get(key)
    if kind == 'write':
        store[key] = a
        return dict(type='write_ok')
    if current is None:
        return dict(type='error', code=20, text='does not exist')
    if kind == 'read':
        return dict(type='read_ok', value=current)
    if current != a:
        return dict(type='error', code=22, text='does not match')
    store[key] = b
    return dict(type='cas_ok')

def operation(msg, op):
    respond = lambda **result: reply(msg, **result)
    if role == 'leader':
        if op[0] == 'read' and LOCAL_READS:
            respond(**execute(op))
            return
        log.append([term, op])
        match_index[node_id] = len(log) - 1
        pending[len(log) - 1] = [term, respond]
    elif leader is not None:
        fields = {k: v for k, v in vars(msg.body).items() if k != 'msg_id'}
        rpc(node_id, leader, lambda m: respond(**{k: v for k, v in vars(m.body).items()
                                                  if k not in ('msg_id', 'in_reply_to')}),
            **fields)
    else:
        respond(type='error', code=11, text='no leader')

def tick():
    if role == 'leader':
        replicate()
    elif time.monotonic() >= deadline:
        become_candidate()

def handle(msg):
    global node_id, node_ids, majority
    body = msg.body
    if body.type == 'init':
        node_id, node_ids = body.node_id, body.node_ids
        majority = len(node_ids) // 2 + 1
        reset_deadline()
        every(HEARTBEAT, tick)
        reply(msg, type='init_ok')
    elif body.type == 'read':
        operation(msg, ['read', body.key, None, None])
    elif body.type == 'write':
        operation(msg, ['write', body.key, body.value, None])
    elif body.type == 'cas':
        operation(msg, ['cas', body.key, getattr(body, 'from'), body.to])
    elif body.type == 'request_vote':
        body.src_id = msg.src
        reply(msg, **request_vote(body))
    elif body.type == 'append_entries':
        reply(msg, **append_entries(msg))
    else:
        logging.warning('unknown message type %s', body.type)

run(handle)
