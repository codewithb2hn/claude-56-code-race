from heapq import heappop, heappush


def reconcile(capacity, events):
    allocations = {}  # customer -> (seats, expiry); expiry None means paid
    expiries = []     # (expiry, customer); stale entries are skipped when popped
    outcomes = {}     # request id -> original result
    used = 0
    result = []

    for now, request, action, customer, seats, lifetime in events:
        while expiries and expiries[0][0] <= now:
            expiry, owner = heappop(expiries)
            current = allocations.get(owner)
            if current is not None and current[1] == expiry:
                used -= current[0]
                del allocations[owner]

        if request not in outcomes:
            accepted = False
            current = allocations.get(customer)

            if action == 'hold':
                if (
                    type(seats) is int and seats > 0
                    and type(lifetime) is int and lifetime > 0
                    and (current is None or current[1] is not None)
                ):
                    total = used - (current[0] if current else 0) + seats
                    if total <= capacity:
                        used = total
                        allocations[customer] = (seats, now + lifetime)
                        heappush(expiries, (now + lifetime, customer))
                        accepted = True
            elif action == 'pay':
                if current is not None and current[1] is not None:
                    allocations[customer] = (current[0], None)
                    accepted = True
            elif action == 'cancel':
                if current is not None:
                    used -= current[0]
                    del allocations[customer]
                    accepted = True

            outcomes[request] = accepted

        result.append((outcomes[request], capacity - used))

    return result
