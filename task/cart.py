"""Shopping cart pricing.

checkout(items, coupons=()) returns the order total in integer cents.

Rules:
- items is a list of dicts: {"sku": str, "unit_cents": int, "qty": int}.
  qty must be a positive integer and unit_cents a non-negative integer,
  otherwise raise ValueError.
- Lines with the same sku are combined before any coupon is applied.
- Coupons are strings:
  - "BOGO:<sku>"  every second unit of that sku is free.
  - "PCT:<n>"     n percent off the subtotal left after BOGO coupons.
                  Only the largest PCT coupon counts.
                  Round the discount to the nearest cent, halves round up.
  - "OFF:<cents>" fixed amount off, applied after the PCT discount.
                  OFF coupons stack.
- Any other coupon string raises ValueError.
- The total is never below 0.
"""


def checkout(items, coupons=()):
    subtotal = 0
    free = {c.split(":", 1)[1] for c in coupons if c.startswith("BOGO:")}
    for item in items:
        if item["qty"] <= 0 or item["unit_cents"] < 0:
            raise ValueError("bad item")
        qty = item["qty"]
        if item["sku"] in free:
            qty -= qty // 2
        subtotal += qty * item["unit_cents"]

    total = subtotal
    for c in coupons:
        kind, _, value = c.partition(":")
        if kind == "BOGO":
            continue
        elif kind == "OFF":
            total -= int(value)
        elif kind == "PCT":
            total -= round(subtotal * int(value) / 100)
        else:
            raise ValueError(f"unknown coupon {c}")
    return total
