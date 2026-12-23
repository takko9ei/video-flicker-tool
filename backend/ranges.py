"""Parse a single HTTP byte range without web framework dependencies."""

import re


class RangeNotSatisfiable(ValueError):
    """The requested range contains no bytes of the file."""


def parse_range(header: str, file_size: int) -> tuple[int, int]:
    """Return inclusive start and end offsets for a single byte range."""
    match = re.fullmatch(r"bytes=([0-9]*)-([0-9]*)", header, re.IGNORECASE | re.ASCII)
    if not match or not any(match.groups()):
        raise ValueError("Invalid byte range")
    if file_size <= 0:
        raise RangeNotSatisfiable("Empty file")

    first, last = match.groups()
    if not first:
        suffix_length = int(last)
        if suffix_length == 0:
            raise RangeNotSatisfiable("Empty suffix")
        return max(0, file_size - suffix_length), file_size - 1

    start = int(first)
    if start >= file_size:
        raise RangeNotSatisfiable("Start beyond end of file")
    end = int(last) if last else file_size - 1
    if end < start:
        raise ValueError("End precedes start")
    return start, min(end, file_size - 1)
