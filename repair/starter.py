def reconcile(capacity, events):
    held, result = {}, []
    for now, req, op, who, qty, ttl in events:
        if op == 'hold':
            held[who] = qty
        elif op == 'cancel':
            held.pop(who, None)
        result.append((True, capacity - sum(held.values())))
    return result
