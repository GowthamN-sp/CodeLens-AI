import re


def safe_filename(filename: str) -> str:
    """Normalize upload names consistently on Windows and POSIX servers."""
    basename = re.split(r"[/\\]", filename)[-1]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", basename).strip(". ")
    if not name:
        raise ValueError("A safe filename could not be created.")
    if len(name.encode("utf-8")) > 240:
        raise ValueError("The document filename is too long.")
    stem = name.split(".", 1)[0].rstrip()
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", stem, re.IGNORECASE):
        raise ValueError("The document filename is reserved. Please rename the file.")
    return name


def validate_source(source: str) -> None:
    """Reject invalid source identifiers instead of addressing another file."""
    if safe_filename(source) != source:
        raise ValueError("Invalid document name.")
