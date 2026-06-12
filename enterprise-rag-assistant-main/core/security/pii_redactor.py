"""Apply user-approved redactions to raw transcript text."""

import re


def redact_text(
    raw_text: str,
    names: list[str],
    phones: list[str],
    addresses: list[str],
    extra: list[str] | None = None,
) -> str:
    """Replace approved strings longest-first to avoid partial overlaps."""
    replacements = (
        [(t, "[NAME]") for t in names]
        + [(t, "[PHONE]") for t in phones]
        + [(t, "[ADDRESS]") for t in addresses]
        + [(t, "[REDACTED]") for t in (extra or [])]
    )
    replacements.sort(key=lambda pair: len(pair[0]), reverse=True)

    result = raw_text
    for term, placeholder in replacements:
        if not term:
            continue
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        result = pattern.sub(placeholder, result)
    return result
