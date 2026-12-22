from heapq import heappop, heappush


def reconcile(capacity, events):
    free = capacity
    allocations = {}  # customer -> (seats, hold id), hold id is None once paid
    expiries = []     # heap of (expiry, hold id, customer); may hold stale entries
    outcomes = {}     # request id -> original accepted flag
    result = []

    for hold_id, (now, request, action, customer, seats, lifetime) in enumerate(events):
        while expiries and expiries[0][0] <= now:
            _, expired_id, owner = heappop(expiries)
            current = allocations.get(owner)
            # Skip entries for holds since replaced, paid or cancelled.
            if current is not None and current[1] == expired_id:
                free += current[0]
                del allocations[owner]

        if request not in outcomes:
            accepted = False
            current = allocations.get(customer)
            if action == 'hold':
                if (type(seats) is int and seats > 0
                        and type(lifetime) is int and lifetime > 0
                        and (current is None or current[1] is not None)):
                    available = free + (current[0] if current else 0)
                    if seats <= available:
                        free = available - seats
                        allocations[customer] = (seats, hold_id)
                        heappush(expiries, (now + lifetime, hold_id, customer))
                        accepted = True
            elif action == 'pay':
                if current is not None and current[1] is not None:
                    allocations[customer] = (current[0], None)
                    accepted = True
            elif action == 'cancel':
                if current is not None:
                    free += current[0]
                    del allocations[customer]
                    accepted = True
            outcomes[request] = accepted

        result.append((outcomes[request], free))
    return result
