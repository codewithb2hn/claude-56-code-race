from heapq import heappop, heappush


def reconcile(capacity, events):
    allocations = {}  # customer -> (seats, expiry), with None for paid seats
    expirations = []
    decisions = {}
    free = capacity
    result = []

    for now, req, op, who, qty, ttl in events:
        while expirations and expirations[0][0] <= now:
            expiry, customer = heappop(expirations)
            current = allocations.get(customer)
            # Replaced, paid or cancelled holds can leave stale heap entries.
            if current is not None and current[1] == expiry:
                free += current[0]
                del allocations[customer]

        if req in decisions:
            result.append((decisions[req], free))
            continue

        seats, expiry = allocations.get(who, (0, None))
        accepted = False
        if op == 'hold':
            if (
                (seats == 0 or expiry is not None)
                and type(qty) is int and 0 < qty <= free + seats
                and type(ttl) is int and ttl > 0
            ):
                expiry = now + ttl
                free += seats - qty
                allocations[who] = (qty, expiry)
                heappush(expirations, (expiry, who))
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
