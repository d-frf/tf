# Lab 3 helper: one round of requests to all servers, waiting for a quorum.
#
#   from phase import phase
#   phase(node_id, node_ids, q, serve, body, done, refused)
#
# Sends body to every server: its own request is answered first, by calling
# serve(body) locally (serve is the function your node also uses to answer that
# request from other servers, returning a dict). Every reply must contain
# ok=True or ok=False. Calls
#   done(replies)     once q replies have ok=True (the list of those q replies);
#   refused(replies)  once enough servers have refused that q oks can no longer
#                     be reached, i.e. more than len(node_ids) - q refusals
#                     (the list of refusals). With 3 servers and q = 2: two.
# Replies arriving afterwards are ignored. Replies are SimpleNamespace objects,
# as in ms.py (r.ok, r.ballot, ...).

from types import SimpleNamespace as sn
from ms import rpc

def phase(node_id, node_ids, q, serve, body, done, refused):
    oks, nos, over = [], [], []

    def collect(r):
        if over:
            return
        (oks if r.ok else nos).append(r)
        if len(oks) == q:
            over.append(True)
            done(oks)
        elif len(nos) > len(node_ids) - q:
            over.append(True)
            refused(nos)

    collect(sn(**serve(sn(**body))))
    for dest in node_ids:
        if dest != node_id:
            rpc(node_id, dest, lambda m: collect(m.body), **body)
