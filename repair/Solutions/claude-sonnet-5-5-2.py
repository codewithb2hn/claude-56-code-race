import heapq


def _is_int(v):
    return type(v) is int


def reconcile(capacity, events):
    # alloc: customer -> (seats, seq, temporary)
    alloc = {}
    seen = {}
    heap = []  # (expiry, seq, customer)
    used = 0
    seq = 0
    result = []
    for now, req, op, who, qty, ttl in events:
        while heap and heap[0][0] <= now:
            _, s, c = heapq.heappop(heap)
            a = alloc.get(c)
            if a is not None and a[2] and a[1] == s:
                used -= a[0]
                del alloc[c]
        if req in seen:
            result.append((seen[req], capacity - used))
            continue
        ok = False
        if op == 'hold':
            if _is_int(qty) and _is_int(ttl) and qty > 0 and ttl > 0:
                old = alloc.get(who)
                if old is None or old[2]:
                    oldq = old[0] if old else 0
                    if used - oldq + qty <= capacity:
                        seq += 1
                        alloc[who] = (qty, seq, True)
                        used += qty - oldq
                        heapq.heappush(heap, (now + ttl, seq, who))
                        ok = True
        elif op == 'pay':
            a = alloc.get(who)
            if a is not None and a[2]:
                alloc[who] = (a[0], a[1], False)
                ok = True
        elif op == 'cancel':
            a = alloc.pop(who, None)
            if a is not None:
                used -= a[0]
                ok = True
        seen[req] = ok
        result.append((ok, capacity - used))
    return result
