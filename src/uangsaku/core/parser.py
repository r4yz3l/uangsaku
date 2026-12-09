import re
from dataclasses import dataclass

AMOUNT_RE = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)\s*(jt|juta|rb|ribu|k)?(?!\w)",
    re.IGNORECASE,
)
MULT = {"k": 1_000, "rb": 1_000, "ribu": 1_000, "jt": 1_000_000, "juta": 1_000_000}


def parse_amount(text: str) -> int | None:
    m = AMOUNT_RE.search(text)
    if not m:
        return None
    num, unit = m.groups()
    value = float(num.replace(".", "").replace(",", "."))
    return round(value * MULT.get((unit or "").lower(), 1))


@dataclass(frozen=True)
class ParseResult:
    amount: int | None
    description: str
    category: str | None
    confident: bool  # False -> bot kasih tombol Ya/Ubah


def parse_expense(text: str) -> ParseResult:
    # TODO (Anggota 2)
    return ParseResult(parse_amount(text), text.strip(), None, False)