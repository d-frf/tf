# Lab 5: the Raft of Lab 4 as a total-order service (a replicated log).
#
# The same rules as raft.py, without the switches and without the key-value
# store: what goes into the log is up to the program that uses it.
#
#   import raftlog
#   raftlog.start(node_id, node_ids, apply)
#       call once, on init. Every node then calls apply(index, op) for every
#       committed entry, in log order (index 1, 2, 3, ...); apply returns a
#       result (any value).
#   raftlog.submit(op, done)
#       put op in the log, through the leader; any node may submit. When this
#       node applies that entry, done(result) is called with what apply
#       returned here. done(None) means the op definitely did not enter the
#       log (no leader known). If the entry is lost (leader change), done is
#       never called and the client times out.
#   raftlog.handle(msg)
#       call for every message: returns True if it was a Raft message.
#   raftlog.applied()
#       index of the last entry applied at this node (0 before the first).
#
# op must be JSON: nodes receive entries decoded from JSON, so apply always
# gets JSON objects as SimpleNamespace (as message bodies) and lists as lists,
# also at the node that submitted.
#
# Trace events: candidate, leader, follower, lost (a committed entry was
# replaced: a safety violation, never expected here).

import json
import logging
import random
import time
from types import SimpleNamespace as sn
from ms import every, reply, rpc, trace

HEARTBEAT = 0.05                 # seconds between append_entries from the leader
ELECTION = (0.3, 0.6)            # election timeout range
BATCH = 100                      # maximum entries per append_entries

node_id, node_ids, majority = None, [], 0
apply_fn = None

term = 0
voted_for = None
log = [[0, None]]                # entries [term, [id, op]]; index 0 is a sentinel
commit_index = 0
last_applied = 0

role = 'follower'
leader = None
deadline = 0
votes = set()
next_index, match_index = {}, {}
waiting = {}                     # id -> done, for ops submitted at this node
counter = 0

def start(my_id, ids, apply):
    global node_id, node_ids, majority, apply_fn
    node_id, node_ids, apply_fn = my_id, ids, apply
    majority = len(node_ids) // 2 + 1
    reset_deadline()
    every(HEARTBEAT, tick)

def applied():
    return last_applied

def submit(op, done):
    global counter
    counter += 1
    entry = json.loads(json.dumps([f'{node_id}.{counter}', op], default=vars),
                       object_hook=lambda x: sn(**x))
    waiting[entry[0]] = done
    if role == 'leader':
        append_local(entry)
    elif leader is not None:
        rpc(node_id, leader, lambda m: m.body.type == 'submit_ok' or failed(entry[0]),
            type='submit', entry=entry)
    else:
        failed(entry[0])

def failed(id):
    done = waiting.pop(id, None)
    if done:
        done(None)

def append_local(entry):
    log.append([term, entry])
    match_index[node_id] = len(log) - 1

def handle(msg):
    body = msg.body
    if body.type == 'request_vote':
        reply(msg, **request_vote(msg.src, body))
    elif body.type == 'append_entries':
        reply(msg, **append_entries(msg))
    elif body.type == 'submit':
        if role == 'leader':
            append_local(body.entry)
            reply(msg, type='submit_ok')
        else:
            reply(msg, type='submit_error')
    else:
        return False
    return True

# Election

def election_timeout():
    return random.uniform(*ELECTION)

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

def request_vote(src, body):
    global voted_for
    if body.term > term:
        become_follower(body.term)
    index, last_term = last()
    up_to_date = (body.last_log_term, body.last_log_index) >= (last_term, index)
    granted = body.term == term and voted_for in (None, src) and up_to_date
    if granted:
        voted_for = src
        reset_deadline()
    return dict(type='request_vote_ok', term=term, granted=granted)

# Replication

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
            if index <= commit_index:
                trace('lost', index=index, commit_index=commit_index)
            del log[index:]
        if index >= len(log):
            log.append(list(entry))
    match = prev + len(body.entries)
    set_commit(min(body.leader_commit, match))
    return dict(type='append_entries_ok', term=term, success=True, match=match)

def advance_commit():
    for n in range(len(log) - 1, commit_index, -1):
        stored = sum(1 for m in node_ids if match_index[m] >= n)
        if stored >= majority and log[n][0] == term:
            set_commit(n)
            return

def set_commit(n):
    global commit_index
    if n > commit_index:
        commit_index = n
        apply()

def apply():
    global last_applied
    while last_applied < commit_index:
        last_applied += 1
        id, op = log[last_applied][1]
        result = apply_fn(last_applied, op)
        done = waiting.pop(id, None)
        if done:
            done(result)

def tick():
    if role == 'leader':
        replicate()
    elif time.monotonic() >= deadline:
        become_candidate()
