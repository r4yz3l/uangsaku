import pytest

from uangsaku.core.parser import parse_amount


@pytest.mark.parametrize(
    "text,expected",
    [
        ("nasi padang 18k", 18_000),
        ("nasi padang 20rb", 20_000),
        ("nasi padang 25000", 25_000),
        ("nasi padang 18.000", 18_000),
        ("laptop 1,5jt", 1_500_000),
    ],
)
def test_parse_amount_formats(text, expected):
    assert parse_amount(text) == expected


def test_no_amount():
    assert parse_amount("nasi padang") is None