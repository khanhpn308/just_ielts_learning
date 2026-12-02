"""Stable identities and compatible lexical keys."""

import unicodedata
from uuid import UUID, uuid5

NAMESPACE = UUID("2bcc3b4a-98a8-4c06-b773-4b4a356dc534")
LEXICAL_KINDS = frozenset({
    "vocabulary", "collocation", "paraphrase", "phrasal_verb", "idiom", "word_family",
})


def lexical_key(expression, pos, sense):
    if unicodedata.unidata_version != "15.0.0":
        raise RuntimeError("Lexical normalization requires Unicode 15.0.0")
    if any(not 1 <= len(value) <= 128 or value.strip(" ") != value for value in (pos, sense)):
        raise ValueError("INVALID_AUTHORED_SENSE")
    normalized = " ".join(unicodedata.normalize("NFKC", expression).casefold().split())
    key = "|".join(part.replace("%", "%25").replace("|", "%7C") for part in (normalized, pos, sense))
    if (any(not 1 <= len(value.encode()) <= 512 for value in (expression, normalized))
            or len(key.encode()) > 1000 or "\0" in expression or "\0" in key):
        raise ValueError("INVALID_LEXICAL_KEY")
    return key


def validate_lexical_key(expression, key):
    parts = key.split("|")
    if len(parts) != 3:
        raise ValueError("INVALID_LEXICAL_KEY")
    pos, sense = (part.replace("%7C", "|").replace("%25", "%") for part in parts[1:])
    if lexical_key(expression, pos, sense) != key:
        raise ValueError("INVALID_LEXICAL_KEY")


def lexical_id(kind, key, imported=None):
    """An imported key-to-ID mapping always wins over a new allocation."""
    if kind not in LEXICAL_KINDS:
        raise ValueError("INVALID_LEXICAL_KIND")
    return (imported or {}).get((kind, key)) or str(uuid5(NAMESPACE, f"{kind}:{key}"))
