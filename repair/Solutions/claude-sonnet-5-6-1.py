from heapq import heappop, heappush


def reconcile(capacity, events):
    seen = {}    # request id -> original outcome
    held = {}    # customer -> (seats, expiry or None if confirmed, serial)
    expiries = []  # heap of (expiry, serial, customer); may contain stale entries
    used, result = 0, []
    for serial, (now, req, op, who, qty, ttl) in enumerate(events):
        while expiries and expiries[0][0] <= now:
            _, old_serial, owner = heappop(expiries)
            entry = held.get(owner)
            # Skip entries for holds since replaced, confirmed or cancelled.
            if entry and entry[1] is not None and entry[2] == old_serial:
                used -= entry[0]
                del held[owner]

        if req in seen:
            result.append((seen[req], capacity - used))
            continue

        entry, ok = held.get(who), False
        if op == 'hold':
            if (type(qty) is int and qty > 0 and type(ttl) is int and ttl > 0
                    and (entry is None or entry[1] is not None)):
                total = used - (entry[0] if entry else 0) + qty
                if total <= capacity:
                    used, ok = total, True
                    held[who] = (qty, now + ttl, serial)
                    heappush(expiries, (now + ttl, serial, who))
        elif op == 'pay':
            if entry and entry[1] is not None:
                held[who], ok = (entry[0], None, serial), True
        elif op == 'cancel':
            if entry:
                used -= entry[0]
                del held[who]
                ok = True

        seen[req] = ok
        result.append((ok, capacity - used))
    return result
