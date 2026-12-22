from heapq import heappop, heappush


def reconcile(capacity, events):
    # customer -> [seats, expiry]; expiry is None once paid
    held = {}
    expiries = []  # heap of (expiry, sequence, customer, allocation)
    outcomes = {}  # request id -> original accepted flag
    result = []
    used = 0

    for seq, (now, req, op, who, qty, ttl) in enumerate(events):
        while expiries and expiries[0][0] <= now:
            _, _, owner, allocation = heappop(expiries)
            # Skip entries for replaced, cancelled or paid allocations.
            if held.get(owner) is allocation and allocation[1] is not None:
                used -= allocation[0]
                del held[owner]

        if req in outcomes:
            result.append((outcomes[req], capacity - used))
            continue

        ok = False
        current = held.get(who)
        if op == 'hold':
            if (type(qty) is int and qty > 0
                    and type(ttl) is int and ttl > 0
                    and (current is None or current[1] is not None)):
                total = used + qty - (current[0] if current else 0)
                if total <= capacity:
                    used = total
                    allocation = held[who] = [qty, now + ttl]
                    heappush(expiries, (now + ttl, seq, who, allocation))
                    ok = True
        elif op == 'pay':
            if current is not None and current[1] is not None:
                current[1] = None
                ok = True
        elif op == 'cancel':
            if current is not None:
                used -= current[0]
                del held[who]
                ok = True

        outcomes[req] = ok
        result.append((ok, capacity - used))

    return result
