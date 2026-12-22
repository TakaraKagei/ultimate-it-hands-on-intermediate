from src.api.menu import subtotal, with_tax


def test_subtotal():
    assert subtotal({"latte": 2, "blend": 1}) == 1580


def test_with_tax_rounds_down():
    assert with_tax(555) == 610
