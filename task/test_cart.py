import pytest
from cart import checkout


def item(sku, cents, qty=1):
    return {"sku": sku, "unit_cents": cents, "qty": qty}


def test_plain_total():
    assert checkout([item("a", 250, 2), item("b", 100)]) == 600


def test_bad_qty():
    with pytest.raises(ValueError):
        checkout([item("a", 100, 0)])


def test_bogo_even():
    assert checkout([item("a", 300, 4)], ["BOGO:a"]) == 600


def test_bogo_odd():
    assert checkout([item("a", 300, 3)], ["BOGO:a"]) == 600


def test_pct_simple():
    assert checkout([item("a", 1000)], ["PCT:10"]) == 900


def test_pct_rounds_half_up():
    # 5% of 250 is 12.5 cents, which rounds up to 13
    assert checkout([item("a", 250)], ["PCT:5"]) == 237


def test_pct_before_off():
    # 10% off 1000 is 900, then 100 off is 800
    assert checkout([item("a", 1000)], ["OFF:100", "PCT:10"]) == 800


def test_only_largest_pct():
    assert checkout([item("a", 1000)], ["PCT:10", "PCT:20"]) == 800


def test_never_negative():
    assert checkout([item("a", 100)], ["OFF:500"]) == 0


def test_unknown_coupon():
    with pytest.raises(ValueError):
        checkout([item("a", 100)], ["FREESHIP"])
