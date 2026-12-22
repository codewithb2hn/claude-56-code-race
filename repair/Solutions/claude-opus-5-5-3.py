import heapq


def _pos_int(x):
    return type(x) is int and x > 0


def reconcile(capacity, events):
    allocs = {}   # customer -> [seats, expiry or None (permanent), token]
    heap = []     # (expiry, token, customer) for temporary holds; lazily invalidated
    seen = {}     # request id -> original accepted bool
    used = 0
    token = 0
    result = []

    for now, req, op, who, qty, ttl in events:
        # Expire all temporary holds with expiry <= now.
        while heap and heap[0][0] <= now:
            _, tok, cust = heapq.heappop(heap)
            a = allocs.get(cust)
            if a is not None and a[2] == tok and a[1] is not None:
                used -= a[0]
                del allocs[cust]

        if req in seen:
            result.append((seen[req], capacity - used))
            continue

        ok = False
        if op == 'hold':
            if _pos_int(qty) and _pos_int(ttl):
                cur = allocs.get(who)
                if cur is None or cur[1] is not None:
                    own = cur[0] if cur is not None else 0
                    if used - own + qty <= capacity:
                        token += 1
                        exp = now + ttl
                        allocs[who] = [qty, exp, token]
                        used += qty - own
                        heapq.heappush(heap, (exp, token, who))
                        ok = True
        elif op == 'pay':
            cur = allocs.get(who)
            if cur is not None and cur[1] is not None:
                cur[1] = None
                ok = True
        elif op == 'cancel':
            cur = allocs.pop(who, None)
            if cur is not None:
                used -= cur[0]
                ok = True

        seen[req] = ok
        result.append((ok, capacity - used))
    return result
