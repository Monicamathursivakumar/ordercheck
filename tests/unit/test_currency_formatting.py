import pytest

from app import format_inr
from app.money import parse_inr_to_paise


@pytest.mark.unit
@pytest.mark.parametrize(
    ("paise", "formatted"),
    [
        (0, "₹0"),
        (1, "₹0.01"),
        (5_000_000, "₹50,000"),
        (12_345_678, "₹1,23,456.78"),
        (-12_345_678, "-₹1,23,456.78"),
    ],
)
def test_currency_format_uses_indian_groups_and_exact_paise(paise, formatted):
    assert format_inr(paise) == formatted


@pytest.mark.unit
@pytest.mark.parametrize(
    ("rupees", "paise"),
    [
        ("49999.99", 4_999_999),
        ("50000.00", 5_000_000),
        ("50000.01", 5_000_001),
        ("99999.99", 9_999_999),
        ("100000.00", 10_000_000),
        ("100000.01", 10_000_001),
    ],
)
def test_rupee_parser_converts_decimal_text_to_exact_integer_paise(rupees, paise):
    assert parse_inr_to_paise(rupees) == paise


@pytest.mark.unit
@pytest.mark.parametrize("amount", ["", "1.001", "1,000.00", "₹50"])
def test_rupee_parser_rejects_ambiguous_or_over_precision_input(amount):
    with pytest.raises(ValueError):
        parse_inr_to_paise(amount)
