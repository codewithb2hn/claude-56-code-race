import heapq


def _is_int(v):
    return type(v) is int


def reconcile(capacity, events):
    # customer -> [seats, expiry (None if confirmed), token]
    alloc = {}
    seen = {}
    heap = []
    used = 0
    token = 0
    result = []
    for now, req, op, who, qty, ttl in events:
        # expire temporary holds
        while heap and heap[0][0] <= now:
            _, tok, c = heapq.heappop(heap)
            a = alloc.get(c)
            if a is not None and a[2] == tok and a[1] is not None:
                used -= a[0]
                del alloc[c]

        if req in seen:
            result.append((seen[req], capacity - used))
            continue

        ok = False
        if op == 'hold':
            if _is_int(qty) and _is_int(ttl) and qty > 0 and ttl > 0:
                a = alloc.get(who)
                if a is None or a[1] is not None:
                    prev = a[0] if a is not None else 0
                    if True:
                        if qty <= capacity - used + prev:
                            token += 1
                            used += qty - prev
                            exp = now + ttl
                            alloc[who] = [qty, exp, token]
                            heapq.heappush(heap, (exp, token, who))
                            ok = True
        elif op == 'pay':
            a = alloc.get(who)
            if a is not None and a[1] is not None:
                a[1] = None
                ok = True
        elif op == 'cancel':
            a = alloc.pop(who, None)
            if a is not None:
                used -= a[0]
                ok = True

        seen[req] = ok
        result.append((ok, capacity - used))
    return result
