#!/usr/bin/env python3
import logging
import time
from ms import run, reply, send, trace

# In-memory store for key-value pairs
# Structure: store[key] = {"value": v, "timestamp": t, "writer": node_id}
store = {}
node_id = None
node_ids = []

def handle(msg):
    global node_id, node_ids
    body = msg.body
    mtype = getattr(body, 'type', None)
    
    if mtype == 'init':
        node_id = body.node_id
        node_ids = body.node_ids
        reply(msg, type='init_ok')
        
    elif mtype == 'read':
        key = body.key
        if key in store:
            reply(msg, type='read_ok', value=store[key]["value"])
        else:
            # Error code 20: key does not exist
            reply(msg, type='error', code=20, text="key does not exist")
            
    elif mtype == 'write':
        key = body.key
        val = body.value
        ts = time.time()
        
        # Update local store
        store[key] = {"value": val, "timestamp": ts, "writer": node_id}
        trace("Update - Write")
        
        # Reply to client
        reply(msg, type='write_ok')
        trace("Reply - Write")
        
        # Propagate asynchronously
        for dest in node_ids:
            if dest != node_id:
                send(node_id, dest, type="replicate_update", key=key, value=val, timestamp=ts, writer_node=node_id)
                trace("Propagate - Write")
                
    elif mtype == 'cas':
        key = body.key
        old_val = getattr(body, 'from')
        new_val = body.to
        
        if key not in store:
            reply(msg, type='error', code=20, text="key does not exist")
        elif store[key]["value"] == old_val:
            ts = time.time()
            # Update local store
            store[key] = {"value": new_val, "timestamp": ts, "writer": node_id}
            trace("Update - cas")

            # Reply to client
            reply(msg, type='cas_ok')
            trace("Reply - cas")
            
            # Propagate asynchronously
            for dest in node_ids:
                if dest != node_id:
                    send(node_id, dest, type="replicate_update", key=key, value=new_val, timestamp=ts, writer_node=node_id)
                    trace("Propagate - cas")
        else:
            # Error code 22: precondition failed (CAS mismatch)
            reply(msg, type='error', code=22, text="precondition failed")
            
    elif mtype == 'replicate_update':
        key = body.key
        req_ts = body.timestamp
        req_writer = body.writer_node
        req_val = body.value
        
        if key not in store:
            store[key] = {"value": req_val, "timestamp": req_ts, "writer": req_writer}
            # trace("Replicate")
        else:
            local_ts = store[key]["timestamp"]
            local_writer = store[key]["writer"]
            
            # LWW (Last-Write-Wins) resolution
            if req_ts > local_ts:
                store[key] = {"value": req_val, "timestamp": req_ts, "writer": req_writer}
            elif req_ts == local_ts:
                # Deterministic tie-breaker
                if req_writer > local_writer:
                    store[key] = {"value": req_val, "timestamp": req_ts, "writer": req_writer}
            # Se o timestamp for inferior e falhar o desempate, a mensagem é simplesmente ignorada
            
    else:
        logging.warning("Unknown message type: %s", mtype)

if __name__ == '__main__':
    run(handle)