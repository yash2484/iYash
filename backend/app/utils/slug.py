"""Pure-Python slug generation (no external dependency)."""
import re
import unicodedata


def slugify(value: str) -> str:
    """Lowercase ASCII slug: alphanumerics kept, runs of other chars become a
    single hyphen, leading/trailing hyphens trimmed. Falls back to ``"app"``
    when the result would be empty."""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    hyphenated = re.sub(r"[^a-z0-9]+", "-", lowered)
    trimmed = hyphenated.strip("-")
    return trimmed or "app"
