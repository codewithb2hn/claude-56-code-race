import heapq


def _pos_int(x):
    return type(x) is int and x > 0


def reconcile(capacity, events):
    # customer -> [seats, expiry or None (permanent), token]
    alloc = {}
    heap = []  # (expiry, token, customer) with lazy invalidation
    seen = {}  # request id -> original accepted boolean
    free = capacity
    token = 0
    result = []

    for now, req, op, who, qty, ttl in events:
        # Expire all temporary holds with expiry <= now.
        while heap and heap[0][0] <= now:
            _, tok, cust = heapq.heappop(heap)
            a = alloc.get(cust)
            if a is not None and a[2] == tok and a[1] is not None:
                free += a[0]
                del alloc[cust]

        if req in seen:
            result.append((seen[req], free))
            continue

        ok = False
        cur = alloc.get(who)
        if op == 'hold':
            if _pos_int(qty) and _pos_int(ttl) and (cur is None or cur[1] is not None):
                avail = free + (cur[0] if cur is not None else 0)
                if qty <= avail:
                    token += 1
                    exp = now + ttl
                    alloc[who] = [qty, exp, token]
                    free = avail - qty
                    heapq.heappush(heap, (exp, token, who))
                    ok = True
        elif op == 'pay':
            if cur is not None and cur[1] is not None:
                cur[1] = None
                ok = True
        elif op == 'cancel':
            if cur is not None:
                free += cur[0]
                del alloc[who]
                ok = True

        seen[req] = ok
        result.append((ok, free))
    return result
