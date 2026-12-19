import pytest

from uangsaku.bot.helpers import (
    catatan_lewat_batas,
    format_rupiah,
    format_tercatat,
    parse_positive_int,
)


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


def test_format_tercatat() -> None:
    assert format_tercatat("nasi padang", 18000, 80000, 62000) == (
        "Tercatat: nasi padang Rp18.000 | Batas hari ini: Rp80.000 | Sisa: Rp62.000"
    )


def test_format_tercatat_sisa_negatif() -> None:
    assert "Sisa: -Rp5.000" in format_tercatat("kopi", 10000, 5000, -5000)

def test_catatan_lewat_batas_aman():
    assert catatan_lewat_batas(100_000, 0) is None
    assert catatan_lewat_batas(100_000, 5_000) is None


def test_catatan_lewat_batas_hari_ini():
    teks = catatan_lewat_batas(100_000, -33_909)
    assert teks is not None
    assert "Rp33.909" in teks
    assert "dihitung ulang" in teks


def test_catatan_jatah_habis():
    teks = catatan_lewat_batas(-8_909, -43_909)
    assert teks is not None
    assert "habis" in teks
    assert "dihitung ulang" not in teks