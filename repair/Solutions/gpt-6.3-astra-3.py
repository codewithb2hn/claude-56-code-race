from heapq import heappop, heappush


def reconcile(capacity, events):
    free = capacity
    allocations = {}  # customer -> (seats, expiry), with None for paid seats
    expirations = []
    decisions = {}
    result = []

    for now, req, op, who, qty, ttl in events:
        while expirations and expirations[0][0] <= now:
            expiry, customer = heappop(expirations)
            current = allocations.get(customer)
            # A queued expiry may belong to a replaced, paid or cancelled hold.
            if current is not None and current[1] == expiry:
                free += current[0]
                del allocations[customer]

        if req in decisions:
            result.append((decisions[req], free))
            continue

        accepted = False
        seats, expiry = allocations.get(who, (0, None))
        if op == 'hold':
            if (
                (seats == 0 or expiry is not None)
                and type(qty) is int and 0 < qty <= free + seats
                and type(ttl) is int and ttl > 0
            ):
                free += seats - qty
                allocations[who] = (qty, now + ttl)
                heappush(expirations, (now + ttl, who))
                accepted = True
        elif op == 'pay' and expiry is not None:
            allocations[who] = (seats, None)
            accepted = True
        elif op == 'cancel' and seats:
            del allocations[who]
            free += seats
            accepted = True

        decisions[req] = accepted
        result.append((accepted, free))

    return result
