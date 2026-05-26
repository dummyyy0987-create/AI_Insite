import re
from typing import Optional


def preprocess_text(text: Optional[str]) -> str:
    """Clean and normalize text."""
    if not text:
        return ""
    # Strip whitespace, normalize newlines, remove double-spaces
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)
    return text


def build_combined_text(
    short_description: Optional[str],
    description: Optional[str],
    resolution_notes: Optional[str] = None
) -> str:
    """Build combined input text for embedding generation."""
    parts = []
    sd = preprocess_text(short_description)
    d = preprocess_text(description)
    rn = preprocess_text(resolution_notes)

    if sd:
        parts.append(f"Short Description: {sd}")
    if d:
        parts.append(f"Description: {d}")
    if rn:
        parts.append(f"Resolution Notes: {rn}")

    return "\n".join(parts)
