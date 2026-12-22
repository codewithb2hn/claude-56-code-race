import heapq


def _is_int(v):
    return type(v) is int


def reconcile(capacity, events):
    alloc = {}  # customer -> [seats, permanent, version]
    heap = []  # (expiry, version, customer)
    seen = {}  # request id -> original outcome
    used = 0
    counter = 0
    result = []
    for now, req, op, who, qty, ttl in events:
        while heap and heap[0][0] <= now:
            _, ver, c = heapq.heappop(heap)
            a = alloc.get(c)
            if a is not None and a[2] == ver and not a[1]:
                used -= a[0]
                del alloc[c]
        if req in seen:
            result.append((seen[req], capacity - used))
            continue
        ok = False
        if op == 'hold':
            if _is_int(qty) and _is_int(ttl) and qty > 0 and ttl > 0:
                a = alloc.get(who)
                if a is None or not a[1]:
                    old = a[0] if a else 0
                    if used - old + qty <= capacity:
                        counter += 1
                        used += qty - old
                        alloc[who] = [qty, False, counter]
                        heapq.heappush(heap, (now + ttl, counter, who))
                        ok = True
        elif op == 'pay':
            a = alloc.get(who)
            if a is not None and not a[1]:
                a[1] = True
                ok = True
        elif op == 'cancel':
            a = alloc.pop(who, None)
            if a is not None:
                used -= a[0]
                ok = True
        seen[req] = ok
        result.append((ok, capacity - used))
    return result
