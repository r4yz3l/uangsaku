import pytest

from uangsaku.bot.helpers import format_rupiah, parse_positive_int


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(0, "Rp0"), (18000, "Rp18.000"), (1500000, "Rp1.500.000"), (-5000, "-Rp5.000")],
)
def test_format_rupiah(amount: int, expected: str) -> None:
    assert format_rupiah(amount) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1500000", 1500000),
        ("1.500.000", 1500000),
        ("Rp 1.500.000", 1500000),
        ("  25 ", 25),
        ("0", None),
        ("-5", None),
        ("abc", None),
        ("1,5jt", None),
        ("", None),
    ],
)
def test_parse_positive_int(text: str, expected: int | None) -> None:
    assert parse_positive_int(text) == expected
