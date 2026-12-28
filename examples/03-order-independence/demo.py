"""Find an order-dependent discount by swapping the same two items."""

from itertools import combinations


def broken(prices):
    """The first item accidentally decides whether the whole cart qualifies."""
    total = sum(prices)
    return total - 10 if prices[0] >= 100 else total


def fixed(prices):
    total = sum(prices)
    return total - 10 if total >= 100 else total


# Expected amounts come from the business rule, independently of either function.
EXAMPLES = [((99,), 99), ((100,), 90), ((20, 30), 50), ((100, 20), 110)]


def first_swap_failure(charge):
    # Pair the smallest price with values near the discount threshold.
    for pair in combinations((1, 99, 100, 101), 2):
        forward, reverse = charge(pair), charge(pair[::-1])
        if forward != reverse:
            return pair, forward, reverse
    return None


def demonstrate(before, after):
    print("Rule: take 10 off once when the cart total reaches 100.")
    for charge in (before, after):
        for cart, expected in EXAMPLES:
            if charge(cart) != expected:
                print(f"Unexpected result for {list(cart)}. Expected {expected}.")
                return 1
    print("Both versions pass all four original examples.")

    mismatch = first_swap_failure(before)
    if mismatch is None:
        print("The original version showed no order dependence.")
        return 1
    pair, forward, reverse = mismatch
    print(f"Before: {list(pair)} costs {forward}, but {list(pair[::-1])} costs {reverse}.")
    if mismatch != ((1, 100), 101, 91):
        print("Expected the two-item counterexample with a total of 101.")
        return 1

    # Both items below 100 can qualify together. Swapping alone misses this bug.
    split = (1, 99)
    if (before(split), before(split[::-1])) != (100, 100):
        print("Expected the original version to miss the discount in both orders.")
        return 1
    print("Before: [1, 99] and [99, 1] both cost 100. The rule says 90.")

    if first_swap_failure(after) is not None or after(pair) != 91 or after(split) != 90:
        print("The revised version failed a swap or an expected amount.")
        return 1
    print("After: both orders cost 91 for [1, 100] and 90 for [1, 99].")
    print("EXAMPLE_03_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(demonstrate(broken, fixed))
