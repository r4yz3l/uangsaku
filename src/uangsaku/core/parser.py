"""Parser pesan pengeluaran. Rule-based, murni logika (tanpa telegram)."""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_CATEGORY = "lainnya"

# Satuan: k/rb/ribu = 1.000, jt/juta = 1.000.000
_UNIT = {
    "k": 1_000,
    "rb": 1_000,
    "ribu": 1_000,
    "jt": 1_000_000,
    "juta": 1_000_000,
}

# Angka + satuan opsional. Lookbehind/lookahead supaya tidak ambil bagian kata.
_AMOUNT_RE = re.compile(
    r"(?<![\w.,])(?:rp\.?\s*)?(\d+(?:[.,]\d+)*)\s*(k|rb|ribu|jt|juta)?(?![\w])",
    re.IGNORECASE,
)

# Kata satuan hitung: angka di depannya = kuantitas, bukan nominal.
_QTY_WORDS = {
    "gelas",
    "porsi",
    "bungkus",
    "biji",
    "buah",
    "pcs",
    "botol",
    "kali",
    "x",
    "bks",
    "cup",
    "potong",
    "lembar",
    "liter",
    "kg",
    "orang",
    "hari",
}

_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "makan": (
        "makan",
        "nasi",
        "ayam",
        "bakso",
        "mie",
        "mi",
        "soto",
        "geprek",
        "warteg",
        "sarapan",
        "lunch",
        "dinner",
        "gorengan",
        "roti",
        "seblak",
        "indomie",
        "kantin",
        "padang",
        "nasgor",
        "ketoprak",
        "pecel",
        "jajan",
    ),
    "minuman": (
        "es",
        "teh",
        "kopi",
        "boba",
        "jus",
        "susu",
        "minum",
        "air",
        "aqua",
        "kopsus",
        "latte",
        "cendol",
        "ngopi",
    ),
    "transport": (
        "ojek",
        "ojol",
        "gojek",
        "grab",
        "bensin",
        "parkir",
        "angkot",
        "bus",
        "kereta",
        "krl",
        "travel",
        "tol",
        "maxim",
        "busway",
        "mrt",
    ),
    "kos": ("kos", "kost", "sewa", "listrik", "wifi", "laundry", "token", "galon"),
    "kuliah": (
        "fotokopi",
        "fotocopy",
        "print",
        "ngeprint",
        "buku",
        "ukt",
        "spp",
        "jilid",
        "materai",
        "alat",
        "tulis",
        "modul",
        "praktikum",
    ),
    "hiburan": (
        "nonton",
        "bioskop",
        "game",
        "netflix",
        "spotify",
        "topup",
        "top-up",
        "karaoke",
        "konser",
        "steam",
    ),
    "pulsa": ("pulsa", "kuota", "paket", "data"),
    "kesehatan": ("obat", "dokter", "apotek", "vitamin", "klinik", "masker"),
}

# Kata yang boleh dibuang dari description kalau hanya kata sambung
_FILLER_RE = re.compile(r"\b(rp\.?|sebesar|seharga|habis|keluar)\b", re.IGNORECASE)


# Kamus tambahan (merek & istilah lokal), digabung ke kamus utama.
_EXTRA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "makan": (
        "kfc", "mcd", "martabak", "sate", "siomay", "batagor", "cilok", "bubur",
    ),
    "minuman": ("chatime", "kenangan", "matcha"),
    "transport": ("pertalite", "pertamax", "spbu", "taksi", "transjakarta"),
    "kos": ("iuran", "kontrakan"),
    "kuliah": ("fc", "jurnal", "skripsi", "bimbingan"),
    "hiburan": ("ngegym", "gym", "futsal", "youtube"),
    "kesehatan": ("paracetamol", "panadol", "puskesmas"),
    "belanja": (
        "sabun", "shampo", "shampoo", "skincare", "tisu", "indomaret", "alfamart",
    ),
}
for _cat, _words in _EXTRA_KEYWORDS.items():
    _CATEGORY_KEYWORDS[_cat] = (*_CATEGORY_KEYWORDS.get(_cat, ()), *_words)


@dataclass(frozen=True)
class ParseResult:
    amount: int | None
    description: str
    category: str
    confident: bool


def parse_amount(token: str) -> int | None:
    """'18k'->18000, '20rb'->20000, '25000', '18.000', '1,5jt'->1500000.

    Return None kalau bukan nominal valid. Selalu int, tidak pakai float.
    """
    m = re.fullmatch(
        r"\s*(?:rp\.?\s*)?(\d+(?:[.,]\d+)*)\s*(k|rb|ribu|jt|juta)?\s*",
        token,
        re.IGNORECASE,
    )
    if not m:
        return None
    num, unit = m.group(1), (m.group(2) or "").lower()
    return _to_int(num, unit)


def _to_int(num: str, unit: str) -> int | None:
    mult = _UNIT.get(unit, 1)
    if unit:
        # Dengan satuan: pemisah tunggal = desimal ("1,5jt", "2.5k"),
        # pemisah banyak = ribuan ("1.500k" jarang, tapi aman).
        parts = re.split(r"[.,]", num)
        if len(parts) == 1:
            return int(parts[0]) * mult
        if len(parts) == 2:
            whole, frac = parts
            # int murni: 1,5jt -> 1*1_000_000 + 5*100_000
            return int(whole) * mult + int(frac) * mult // (10 ** len(frac))
        return None
    # Tanpa satuan: titik/koma = pemisah ribuan ("18.000", "1,500,000")
    parts = re.split(r"[.,]", num)
    if len(parts) > 1 and not all(len(p) == 3 for p in parts[1:]):
        return None  # "18.5" tanpa satuan = ambigu
    return int("".join(parts))


def _guess_category(text: str) -> str | None:
    words = set(re.findall(r"[a-z\-]+", text.lower()))
    scores = {cat: len(words & set(kws)) for cat, kws in _CATEGORY_KEYWORDS.items()}
    best = max(scores.values(), default=0)
    if best == 0:
        return None
    top = [c for c, s in scores.items() if s == best]
    # Seri antar kategori = tidak yakin. "es teh" (minuman, 2) menang atas "makan" (0).
    return top[0] if len(top) == 1 else None


def _is_quantity(text: str, match: re.Match[str]) -> bool:
    """Angka tanpa satuan uang yang diikuti kata hitung (mis. '2 gelas')."""
    if match.group(2):
        return False
    after = text[match.end() :].split(maxsplit=1)
    return bool(after) and after[0].lower().strip(".,") in _QTY_WORDS


_SLANG_VALUE = {
    "seceng": 1_000,
    "goceng": 5_000,
    "ceban": 10_000,
    "noban": 20_000,
    "gocap": 50_000,
    "sejuta": 1_000_000,
}
_SLANG_RE = re.compile(
    r"\b(?:(\d+)\s*)?(seceng|goceng|ceban|noban|gocap|sejuta)\b",
    re.IGNORECASE,
)
_HALF_MILLION_RE = re.compile(r"\bsetengah\s+juta\b", re.IGNORECASE)
_RBAN_RE = re.compile(r"(?<=\d)\s*rban\b", re.IGNORECASE)


def _slang_to_number(m: re.Match[str]) -> str:
    mult = int(m.group(1) or 1)
    return str(_SLANG_VALUE[m.group(2).lower()] * mult)


def _normalize(text: str) -> str:
    """Ubah slang nominal jadi angka: 'ceban'->'10000', '20rban'->'20rb'."""
    text = _HALF_MILLION_RE.sub("500000", text)
    text = _SLANG_RE.sub(_slang_to_number, text)
    return _RBAN_RE.sub("rb", text)


def parse_expense(text: str) -> ParseResult:
    """Parse pesan bebas jadi ParseResult. Tidak pernah raise."""
    raw = _normalize((text or "").strip())
    candidates: list[tuple[re.Match[str], int]] = []
    qty_hits = 0

    for m in _AMOUNT_RE.finditer(raw):
        if _is_quantity(raw, m):
            qty_hits += 1
            continue
        value = _to_int(m.group(1), (m.group(2) or "").lower())
        if value is not None and value > 0:
            candidates.append((m, value))

    # Pilih nominal: kalau ada angka bersatuan uang, itu yang diprioritaskan.
    with_unit = [c for c in candidates if c[0].group(2)]
    pool = with_unit or candidates
    # Angka telanjang kecil (<100) tanpa satuan hampir pasti kuantitas.
    if not with_unit:
        pool = [c for c in candidates if c[1] >= 100]

    chosen = pool[0] if pool else None
    amount = chosen[1] if chosen else None

    # Description = teks tanpa nominal terpilih
    desc = raw
    if chosen:
        s, e = chosen[0].span()
        desc = raw[:s] + " " + raw[e:]
    desc = _FILLER_RE.sub(" ", desc)
    desc = re.sub(r"\s+", " ", desc).strip(" ,.-")

    category = _guess_category(desc)

    ambiguous_amount = (
        len(pool) > 1
        or (chosen is not None and qty_hits > 0 and len(with_unit) == 0)
        or (qty_hits > 0 and chosen is not None and _has_extra_number(raw, chosen))
    )
    confident = amount is not None and not ambiguous_amount and category is not None

    return ParseResult(
        amount=amount,
        description=desc,
        category=category or DEFAULT_CATEGORY,
        confident=confident,
    )


def _has_extra_number(raw: str, chosen: tuple[re.Match[str], int]) -> bool:
    """Ada angka lain selain nominal terpilih (mis. kuantitas '2 gelas')."""
    s, e = chosen[0].span()
    rest = raw[:s] + " " + raw[e:]
    return re.search(r"\d", rest) is not None
