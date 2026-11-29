"""Reference lexical normalization for the isolated P04 attestation operator."""
import sys
import unicodedata

NORMALIZER = "lexical-nfkc-casefold-u15-v1"


def lexical_identity(expression: str, pos: str, sense: str) -> tuple[str, str]:
    if (sys.implementation.name, sys.version_info[:2], unicodedata.unidata_version) != (
        "cpython", (3, 12), "15.0.0"
    ):
        raise RuntimeError("P04 requires CPython 3.12 with Unicode 15.0.0")
    if any(not 1 <= len(value) <= 128 or value.strip(" ") != value for value in (pos, sense)):
        raise ValueError("Supply the authored POS and stable sense")
    normalized = " ".join(unicodedata.normalize("NFKC", expression).casefold().split())
    key = "|".join(part.replace("%", "%25").replace("|", "%7C") for part in (normalized, pos, sense))
    if (any(not 1 <= len(value.encode("utf-8")) <= 512 for value in (expression, normalized))
        or len(key.encode("utf-8")) > 1000 or "\0" in key or "\0" in expression):
        raise ValueError("Lexical identity exceeds P01 bounds or has invalid PostgreSQL text")
    return normalized, key
