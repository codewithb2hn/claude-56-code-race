import heapq


def _is_pos_int(x):
    return type(x) is int and x > 0


def reconcile(capacity, events):
    # customer -> [seats, expiry (None if confirmed), token]
    alloc = {}
    heap = []  # (expiry, token, customer)
    seen = {}  # request id -> original accepted bool
    used = 0
    token = 0
    result = []

    for now, req, op, who, qty, ttl in events:
        # Expire all temporary holds with expiry <= now.
        while heap and heap[0][0] <= now:
            _, tok, cust = heapq.heappop(heap)
            a = alloc.get(cust)
            if a is not None and a[2] == tok and a[1] is not None:
                used -= a[0]
                del alloc[cust]

        if req in seen:
            result.append((seen[req], capacity - used))
            continue

        ok = False
        if op == 'hold':
            if _is_pos_int(qty) and _is_pos_int(ttl):
                cur = alloc.get(who)
                if cur is None or cur[1] is not None:
                    own = cur[0] if cur is not None else 0
                    if qty <= capacity - used + own:
                        token += 1
                        expiry = now + ttl
                        used += qty - own
                        alloc[who] = [qty, expiry, token]
                        heapq.heappush(heap, (expiry, token, who))
                        ok = True
        elif op == 'pay':
            cur = alloc.get(who)
            if cur is not None and cur[1] is not None:
                cur[1] = None
                ok = True
        elif op == 'cancel':
            cur = alloc.pop(who, None)
            if cur is not None:
                used -= cur[0]
                ok = True

        seen[req] = ok
        result.append((ok, capacity - used))

    return result
