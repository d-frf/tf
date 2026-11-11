#!/usr/bin/env python3

import logging
from ms import run, reply

# In-memory store for key-value pairs
store = {}

def handle(msg):
    body = msg.body
    mtype = getattr(body, 'type', None)
    
    if mtype == 'init':
        reply(msg, type='init_ok')
        
    elif mtype == 'read':
        key = body.key
        if key in store:
            reply(msg, type='read_ok', value=store[key])
        else:
            # Error code 20: key does not exist
            reply(msg, type='error', code=20, text="key does not exist")
            
    elif mtype == 'write':
        store[body.key] = body.value
        reply(msg, type='write_ok')
        
    elif mtype == 'cas':
        key = body.key
        old_val = getattr(body, 'from')
        new_val = body.to
        
        if key not in store:
            reply(msg, type='error', code=20, text="key does not exist")
        elif store[key] == old_val:
            store[key] = new_val
            reply(msg, type='cas_ok')
        else:
            # Error code 22: precondition failed (CAS mismatch)
            reply(msg, type='error', code=22, text="precondition failed")
            
    else:
        logging.warning("Unknown message type: %s", mtype)

if __name__ == '__main__':
    run(handle)