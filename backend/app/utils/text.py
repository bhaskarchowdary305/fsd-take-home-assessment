"""Text normalization and similarity helpers."""

import re
import unicodedata

STOP_WORDS = frozenset({
    "a", "an", "and", "the", "of", "for", "with", "to", "in", "on", "at",
    "re", "meeting",
})

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def normalize_text(value: str | None) -> str:
    """Lowercase, strip accents and collapse whitespace."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii")
    return " ".join(ascii_text.lower().split())


def tokenize(value: str | None) -> set[str]:
    """Return meaningful lowercase tokens from free text."""
    tokens = TOKEN_PATTERN.findall(normalize_text(value))
    return {token for token in tokens if token not in STOP_WORDS}


def jaccard(left: set[str], right: set[str]) -> float:
    """Jaccard similarity of two token sets."""
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def containment(left: set[str], right: set[str]) -> float:
    """Share of the smaller token set contained in the larger one."""
    if not left or not right:
        return 0.0
    return len(left & right) / min(len(left), len(right))


def is_valid_email(value: str | None) -> bool:
    """Check whether a string is a syntactically valid email address."""
    return bool(value) and bool(EMAIL_PATTERN.match(value.strip()))


def email_local_part(value: str) -> str:
    """Return the part of an email address before the `@`."""
    return value.split("@", 1)[0].lower()


def email_domain(value: str) -> str:
    """Return the domain of an email address."""
    return value.split("@", 1)[1].lower() if "@" in value else ""


def person_handle(full_name: str | None) -> str:
    """Convert a full name into a `first.last` email handle."""
    tokens = [
        re.sub(r"[^a-z]", "", token)
        for token in normalize_text(full_name).split()
    ]
    tokens = [token for token in tokens if token]
    if len(tokens) < 2:
        return ""
    return f"{tokens[0]}.{tokens[-1]}"
