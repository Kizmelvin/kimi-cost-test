import pytest
from cart import checkout


def item(sku, cents, qty=1):
    return {"sku": sku, "unit_cents": cents, "qty": qty}


def test_hidden_merge_before_bogo():
    # two separate lines of the same sku still earn a free unit
    assert checkout([item("a", 300), item("a", 300)], ["BOGO:a"]) == 300


def test_hidden_pct_after_bogo():
    # BOGO first: 4 units -> pay for 2 = 1000, then 10% off = 900
    assert checkout([item("a", 500, 4)], ["PCT:10", "BOGO:a"]) == 900


def test_hidden_off_stacks():
    assert checkout([item("a", 1000)], ["OFF:100", "OFF:250"]) == 650


def test_hidden_everything():
    # a: 3 units with BOGO -> pay 2 x 999 = 1998; b: 1 x 1 = 1
    # subtotal 1999, 15% = 299.85 -> 300, minus OFF 200 -> 1499
    items = [item("a", 999, 2), item("b", 1), item("a", 999)]
    assert checkout(items, ["OFF:200", "BOGO:a", "PCT:5", "PCT:15"]) == 1499
