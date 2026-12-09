import pytest

from uangsaku.core.parser import parse_amount, parse_expense


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("18k", 18_000),
        ("20rb", 20_000),
        ("25000", 25_000),
        ("18.000", 18_000),
        ("1,5jt", 1_500_000),
        ("2jt", 2_000_000),
        ("15ribu", 15_000),
        ("Rp 12.500", 12_500),
        ("1.250.000", 1_250_000),
        ("2,5k", 2_500),
        ("abc", None),
        ("18.5", None),
        ("", None),
    ],
)
def test_parse_amount(token: str, expected: int | None) -> None:
    assert parse_amount(token) == expected


# (pesan, amount, kategori, confident)
CASES = [
    ("makan siang nasi padang 18k", 18_000, "makan", True),
    ("bakso 15rb", 15_000, "makan", True),
    ("geprek 20k", 20_000, "makan", True),
    ("sarapan bubur 12.000", 12_000, "makan", True),
    ("indomie telur 7000", 7_000, "makan", True),
    ("kopi 10k", 10_000, "minuman", True),
    ("boba 25rb", 25_000, "minuman", True),
    ("es teh 5k", 5_000, "minuman", True),
    ("ojek ke kampus 12k", 12_000, "transport", True),
    ("grab 22.000", 22_000, "transport", True),
    ("parkir 2rb", 2_000, "transport", True),
    ("bensin 20k", 20_000, "transport", True),
    ("bayar kos 1,5jt", 1_500_000, "kos", True),
    ("laundry 35rb", 35_000, "kos", True),
    ("fotokopi modul 8k", 8_000, "kuliah", True),
    ("print tugas 6000", 6_000, "kuliah", True),
    ("nonton bioskop 40k", 40_000, "hiburan", True),
    ("topup game 50rb", 50_000, "hiburan", True),
    ("pulsa 25k", 25_000, "pulsa", True),
    ("beli obat 15k", 15_000, "kesehatan", True),
    ("Rp 30.000 ngopi kopi", 30_000, "minuman", True),
    ("25k bakso", 25_000, "makan", True),
    # gaul / typo ringan
    ("jajan gorengan 5rb", 5_000, "makan", True),
    ("ngeprint skripsi 14k", 14_000, "kuliah", True),
    # slang & format tambahan
    ("makan ceban", 10_000, "makan", True),
    ("kopi goceng", 5_000, "minuman", True),
    ("bensin 2 ceban", 20_000, "transport", True),
    ("bayar kos sejuta", 1_000_000, "kos", True),
    ("bayar ukt setengah juta", 500_000, "kuliah", True),
    ("es teh 20rban", 20_000, "minuman", True),
    ("nasi goreng Rp10.000", 10_000, "makan", True),
    ("print tugas 10 k", 10_000, "kuliah", True),
    ("laundry 1.5jt", 1_500_000, "kos", True),
    # kamus kategori diperluas
    ("kfc 35k", 35_000, "makan", True),
    ("martabak manis 30rb", 30_000, "makan", True),
    ("makan di warung nomor 5 20k", 20_000, "makan", True),
    ("chatime 28k", 28_000, "minuman", True),
    ("pertalite 15k", 15_000, "transport", True),
    ("transjakarta 3.500", 3_500, "transport", True),
    ("iuran kontrakan 300rb", 300_000, "kos", True),
    ("fc jurnal 5rb", 5_000, "kuliah", True),
    ("ngegym 50k", 50_000, "hiburan", True),
    ("beli paracetamol 5k", 5_000, "kesehatan", True),
    ("sabun shampo 25k", 25_000, "belanja", True),
    ("alfamart 40k", 40_000, "belanja", True),
    # kasus pinggiran
    ("beli es teh Rp 5.000,-", 5_000, "minuman", True),
    ("Makan Siang 18K", 18_000, "makan", True),
    ("ojek 12k pp", 12_000, "transport", True),
    ("bayar kos 1.500.000", 1_500_000, "kos", True),
    ("kopi  10k  ", 10_000, "minuman", True),
    # tidak confident
    ("es teh 2 gelas 10k", 10_000, None, False),
    ("beli sesuatu 10k", 10_000, "lainnya", False),
    ("makan siang", None, "makan", False),
    ("", None, "lainnya", False),
    ("halo bot", None, "lainnya", False),
    ("es teh 2 gelas ceban", 10_000, None, False),
    ("beli mie indomaret 15k", 15_000, None, False),
    ("kopi 10k bakso 15k", 10_000, None, False),
    ("tanggal 12 beli kopi", None, None, False),
]


@pytest.mark.parametrize(("text", "amount", "category", "confident"), CASES)
def test_parse_expense(
    text: str, amount: int | None, category: str | None, confident: bool
) -> None:
    r = parse_expense(text)
    assert r.amount == amount
    assert r.confident is confident
    if category is not None:
        assert r.category == category


def test_amount_is_int_not_float() -> None:
    assert type(parse_expense("bayar kos 1,5jt").amount) is int


def test_description_strips_amount() -> None:
    r = parse_expense("makan siang nasi padang 18k")
    assert "18" not in r.description
    assert r.description == "makan siang nasi padang"


def test_never_raises_on_garbage() -> None:
    for s in ["   ", "!!!", "k", "rb 5", "99999999999999999999 k"]:
        parse_expense(s)


def test_accuracy_at_least_95_percent() -> None:
    ok = 0
    for text, amount, category, confident in CASES:
        r = parse_expense(text)
        if (
            r.amount == amount
            and r.confident is confident
            and (category is None or r.category == category)
        ):
            ok += 1
    assert ok / len(CASES) >= 0.95
