# src/transformation/normalisation/clean.py
import re

# German generic words the LLM sometimes keeps after a product name ("MES-Systeme", "MS-Office-Produkte").
# Only removed as the LAST word and only if something is left ("Systeme" alone stays as it is).
# Chosen from real extraction output; "Management", "Services", "Tools" are NOT here on purpose
# ("Identity Management" must not become "identity").
GENERIC_TAILS = {
    "system", "systeme", "systemen", "betriebssystem", "betriebssysteme", "betriebssystemen",
    "produkt", "produkte", "software", "lösung", "lösungen",
    "technologie", "technologien", "anwendung", "anwendungen", "plattform", "plattformen",
    "kenntnisse", "zugang", "zugänge", "konfiguration", "umgebung", "umgebungen",
}

_SEPARATORS = re.compile(r"[\s\-_]+")


def clean_skill(raw_skill: str) -> str:
    """Returns a matching key for a raw skill: lowercase, generic tail removed,
    spaces/hyphens/underscores dropped.

    The key is only for grouping ("Office365", "Office 365" -> "office365";
    "Windows-Server", "Windows Server" -> "windowsserver"), not for display.
    """
    words = [w for w in _SEPARATORS.split(raw_skill.strip().lower()) if w]
    if len(words) > 1 and words[-1] in GENERIC_TAILS:
        words = words[:-1]
    return "".join(words)
