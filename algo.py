def merge_sorted(a, b, key=lambda x: x):
    result = []
    i = j = 0
    while i < len(a) and j < len(b):
        if key(a[i]) <= key(b[j]):
            result.append(a[i]); i += 1
        else:
            result.append(b[j]); j += 1
    return result + a[i:] + b[j:]

def second_highest_fare(fares):
    first = second = None
    for fare in fares:
        if first is None or fare > first:
            second, first = first, fare
        elif fare != first and (second is None or fare > second):
            second = fare
    return second

def duplicate_bookings(bookings):
    counts = {}
    for booking in bookings:
        pair = (booking['passenger_id'], booking['trip_id'])
        counts[pair] = counts.get(pair, 0) + 1
    return sorted(pair for pair in counts if counts[pair] > 1)

def pairs_for_budget_nested(fares, budget):
    pairs = []
    comparisons = 0
    for i in range(len(fares)):
        for j in range(i+1, len(fares)):
            comparisons += 1
            if fares[i] + fares[j] == budget:
                pairs.append((i,j))
    return pairs, comparisons

def pairs_for_budget_hashed(fares, budget):
    seen = {}
    pairs = []
    for j, fare in enumerate(fares):
        for i in seen.get(budget-fare, []):
            pairs.append((i,j))
        seen.setdefault(fare, []).append(j)
    return sorted(pairs), len(fares)

def cosine_similarity(a,b):
    length = sum(x*x for x in a)**0.5 * sum(y*y for y in b)**0.5
    return sum(x*y for x,y in zip(a,b))/length if length else 0.0
