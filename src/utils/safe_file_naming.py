# src/utils/safe_file_naming.py
import re

# Characters that carry meaning in a search query but are illegal in file names.
# Replaced with readable text BEFORE the generic cleanup, so that
# "C++" -> "cpp", "C#" -> "csharp" instead of both collapsing into "c".
CHAR_REPLACEMENTS = {
    "+": "p",
    "#": "sharp",
    "&": "and",
    "/": "_or_",
    "\\": "_or_",
}

MAX_FILENAME_LENGTH = 80


def safe_filename(text: str) -> str:
    """Converts a free-form search query into a string safe to use as a file name.

    "C++ Developer" -> "cpp_developer"
    """
    result = text.lower()

    for char, replacement in CHAR_REPLACEMENTS.items():
        result = result.replace(char, replacement)

    # Anything that is not a letter/digit/underscore (Unicode-aware, so Cyrillic
    # is kept) becomes "_"; this removes / \ : * ? " < > | and whitespace.
    result = re.sub(r"\W+", "_", result)
    # "c / c++" -> "c _or_ cpp" -> "c__or__cpp": collapse repeated underscores
    result = re.sub(r"_+", "_", result)
    result = result.strip("_")[:MAX_FILENAME_LENGTH].strip("_")

    return result or "unnamed"


if __name__ == "__main__":
    for sample in ["Data Scientist", "C++ Developer", "C# / .NET", "../etc/passwd", "Python: ML?", "C / C++", "ML\\AI", "Дата Саєнтіст", "+++", ""]:
        print(f"{sample!r:22} -> {safe_filename(sample)!r}")
