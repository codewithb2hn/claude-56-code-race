from heapq import heappop, heappush


def reconcile(capacity, events):
    # Each allocation stores (seats, hold request id). None marks a payment.
    allocations = {}
    outcomes = {}
    expirations = []
    free = capacity
    result = []

    for now, req, op, who, qty, ttl in events:
        while expirations and expirations[0][0] <= now:
            _, customer, hold_id = heappop(expirations)
            current = allocations.get(customer)
            # A replaced, paid or cancelled hold leaves a stale heap entry.
            if current is not None and current[1] == hold_id:
                free += current[0]
                del allocations[customer]

        if req in outcomes:
            result.append((outcomes[req], free))
            continue

        current = allocations.get(who)
        accepted = False
        if op == 'hold':
            previous = current[0] if current is not None else 0
            if (
                (current is None or current[1] is not None)
                and type(qty) is int and 0 < qty <= free + previous
                and type(ttl) is int and ttl > 0
            ):
                free += previous - qty
                allocations[who] = (qty, req)
                heappush(expirations, (now + ttl, who, req))
                accepted = True
        elif op == 'pay' and current is not None and current[1] is not None:
            allocations[who] = (current[0], None)
            accepted = True
        elif op == 'cancel' and current is not None:
            free += current[0]
            del allocations[who]
            accepted = True

        outcomes[req] = accepted
        result.append((accepted, free))
    return result
